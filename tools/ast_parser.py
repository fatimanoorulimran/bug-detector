
import ast
import json
from crewai.tools import tool


class RiskyCodeVisitor(ast.NodeVisitor):

    def __init__(self, source_lines):
        self.source_lines = source_lines
        self.risks = []
        self.function_stack = []
        self.with_depth = 0
        self.sql_variables = set()

    def add_risk(self, node, rule, category, message):
        function = (
            self.function_stack[-1]
            if self.function_stack
            else "module-level"
        )

        self.risks.append({
            "rule": rule,
            "category": category,
            "line": getattr(node, "lineno", 1),
            "function": function,
            "message": message
        })

    def visit_FunctionDef(self, node):
        self.function_stack.append(node.name)

        for default in node.args.defaults:
            if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                self.add_risk(
                    default,
                    "mutable_default",
                    "logic",
                    "Function uses a mutable default argument."
                )

        self.generic_visit(node)
        self.function_stack.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_With(self, node):
        self.with_depth += 1
        self.generic_visit(node)
        self.with_depth -= 1

    visit_AsyncWith = visit_With

    def visit_ExceptHandler(self, node):
        if node.type is None:
            self.add_risk(
                node,
                "bare_except",
                "error_handling",
                "Bare except catches all exceptions."
            )

        self.generic_visit(node)

    def visit_Assign(self, node):
        value = node.value

        for target in node.targets:
            if isinstance(target, ast.Name):
                variable = target.id
                variable_lower = variable.lower()

                secret_words = (
                    "password", "secret", "token", "api_key"
                )

                if (
                    any(word in variable_lower for word in secret_words)
                    and isinstance(value, ast.Constant)
                    and isinstance(value.value, str)
                ):
                    self.add_risk(
                        node,
                        "hardcoded_secret",
                        "security",
                        f"Possible hardcoded secret in {variable}."
                    )

                if isinstance(value, (ast.BinOp, ast.JoinedStr)):
                    self.sql_variables.add(variable)

        self.generic_visit(node)

    def visit_AugAssign(self, node):
        if (
            isinstance(node.target, ast.Name)
            and node.target.id in self.sql_variables
            and isinstance(node.op, (ast.Add, ast.Mod))
        ):
            self.sql_variables.add(node.target.id)

        self.generic_visit(node)

    def visit_AnnAssign(self, node):
        if isinstance(node.target, ast.Name):
            variable = node.target.id
            variable_lower = variable.lower()

            secret_words = (
                "password", "secret", "token", "api_key"
            )

            if (
                any(word in variable_lower for word in secret_words)
                and isinstance(node.value, ast.Constant)
                and isinstance(node.value.value, str)
            ):
                self.add_risk(
                    node,
                    "hardcoded_secret",
                    "security",
                    f"Possible hardcoded secret in {variable}."
                )

            if isinstance(node.value, (ast.BinOp, ast.JoinedStr)):
                self.sql_variables.add(variable)

        self.generic_visit(node)

    def visit_Call(self, node):
        name = ""
        full_name = ""

        if isinstance(node.func, ast.Name):
            name = node.func.id

        try:
            full_name = ast.unparse(node.func)
        except Exception:
            pass

        # eval and exec
        if name in ("eval", "exec"):
            self.add_risk(
                node,
                name,
                "security",
                f"Use of {name} can execute unsafe code."
            )

        # os.system
        if full_name == "os.system":
            self.add_risk(
                node,
                "os_system",
                "security",
                "os.system may allow command injection."
            )

        # subprocess shell=True
        if full_name.startswith("subprocess."):
            for keyword in node.keywords:
                if (
                    keyword.arg == "shell"
                    and isinstance(keyword.value, ast.Constant)
                    and keyword.value.value is True
                ):
                    self.add_risk(
                        node,
                        "shell_true",
                        "security",
                        "subprocess call uses shell=True."
                    )

        # Unsafe pickle
        if full_name in ("pickle.load", "pickle.loads"):
            self.add_risk(
                node,
                "unsafe_pickle",
                "security",
                "Pickle may load unsafe data."
            )

        # Unsafe YAML
        if full_name == "yaml.load":
            safe_loader = any(
                keyword.arg == "Loader"
                and "SafeLoader" in ast.unparse(keyword.value)
                for keyword in node.keywords
            )

            if not safe_loader:
                self.add_risk(
                    node,
                    "unsafe_yaml_load",
                    "security",
                    "yaml.load is used without SafeLoader."
                )

        # File opened without with
        if name == "open" and self.with_depth == 0:
            self.add_risk(
                node,
                "open_without_with",
                "resource_leak",
                "File is opened without a with statement."
            )

        # SQL query detection
               # SQL query detection
        if node.args and full_name.endswith(".execute"):
            query = node.args[0]

            is_unsafe_query = (
                isinstance(query, (ast.JoinedStr, ast.BinOp))
                or (
                    isinstance(query, ast.Name)
                    and query.id in self.sql_variables
                )
            )

            if is_unsafe_query:
                self.add_risk(
                    node,
                    "sql_string_building",
                    "security",
                    "SQL query may use unsafe string building."
                )

        self.generic_visit(node)

    def visit_BinOp(self, node):
        if isinstance(node.op, ast.Div):
            if isinstance(node.right, ast.Name):
                variable = node.right.id
                current_line = node.lineno

                nearby_lines = self.source_lines[
                    max(0, current_line - 6):current_line - 1
                ]

                checked = any(
                    variable in line and (
                        "== 0" in line
                        or "!= 0" in line
                        or "if not " + variable in line
                    )
                    for line in nearby_lines
                )

                if not checked:
                    self.add_risk(
                        node,
                        "possible_division_by_zero",
                        "logic",
                        f"Division by '{variable}' without nearby zero check."
                    )

        self.generic_visit(node)


def find_sql_variables(tree):
    sql_variables = set()

    for node in ast.walk(tree):

        if isinstance(node, ast.Assign):
            if isinstance(node.value, (ast.BinOp, ast.JoinedStr)):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        sql_variables.add(target.id)

        elif isinstance(node, ast.AnnAssign):
            if isinstance(node.value, (ast.BinOp, ast.JoinedStr)):
                if isinstance(node.target, ast.Name):
                    sql_variables.add(node.target.id)

    return sql_variables


def get_structure(tree):
    functions = []
    classes = []
    imports = []

    for node in ast.walk(tree):

        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            calls = []

            for child in ast.walk(node):
                if isinstance(child, ast.Call):
                    try:
                        calls.append(ast.unparse(child.func))
                    except Exception:
                        pass

            functions.append({
                "name": node.name,
                "start_line": node.lineno,
                "end_line": node.end_lineno,
                "arguments": [
                    arg.arg for arg in node.args.args
                ],
                "called_functions": sorted(set(calls))
            })

        elif isinstance(node, ast.ClassDef):
            classes.append({
                "name": node.name,
                "start_line": node.lineno,
                "end_line": node.end_lineno
            })

        elif isinstance(node, ast.Import):
            for item in node.names:
                imports.append(item.name)

        elif isinstance(node, ast.ImportFrom):
            imports.append(node.module or "")

    return {
        "functions": functions,
        "classes": classes,
        "imports": sorted(set(imports))
    }


@tool("AST Parser")
def ast_parser(path: str) -> str:
    """Analyze Python code and return functions, classes, imports
    and risky code patterns with their line numbers."""

    try:
        with open(path, encoding="utf-8", errors="replace") as file:
            source = file.read()

        source_lines = source.splitlines()
        tree = ast.parse(source, filename=path)

        visitor = RiskyCodeVisitor(source_lines)

        # Scan SQL variables before visiting the AST
        visitor.sql_variables = find_sql_variables(tree)

        visitor.visit(tree)

        result = get_structure(tree)
        result["file"] = path
        result["risky_constructs"] = visitor.risks
        result["syntax_error"] = None

        return json.dumps(result, indent=2)

    except SyntaxError as error:
        return json.dumps({
            "file": path,
            "functions": [],
            "classes": [],
            "imports": [],
            "risky_constructs": [{
                "rule": "syntax_error",
                "category": "error_handling",
                "line": error.lineno,
                "function": "module-level",
                "message": error.msg
            }],
            "syntax_error": {
                "line": error.lineno,
                "message": error.msg
            }
        }, indent=2)

    except OSError as error:
        return json.dumps({
            "error": f"Cannot read file: {error}"
        }, indent=2)
