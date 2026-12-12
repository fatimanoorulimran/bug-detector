
# Bug Patterns Knowledge Base

## 1. Hardcoded Secrets
- Category: Security
- Description: Passwords, API keys, or tokens written directly in source code.
- CWE: CWE-798
- Severity: High

## 2. SQL Injection
- Category: Security
- Description: Building SQL queries using untrusted user input.
- CWE: CWE-89
- Severity: Critical

## 3. Unsafe Eval or Exec
- Category: Security
- Description: Executing untrusted input using eval() or exec().
- CWE: CWE-95
- Severity: Critical

## 4. Command Injection
- Category: Security
- Description: Running system commands with untrusted input.
- CWE: CWE-78
- Severity: Critical

## 5. Unsafe Deserialization
- Category: Security
- Description: Loading untrusted data using unsafe deserialization.
- CWE: CWE-502
- Severity: High

## 6. Division by Zero
- Category: Logic
- Description: Dividing a number without checking whether the divisor is zero.
- CWE: CWE-369
- Severity: Medium

## 7. Bare Except
- Category: Error Handling
- Description: Using except without specifying an exception type.
- CWE: CWE-396
- Severity: Medium

## 8. Resource Leak
- Category: Resource Leak
- Description: Opening files without properly closing them.
- CWE: CWE-775
- Severity: Medium

## 9. Mutable Default Arguments
- Category: Logic
- Description: Using mutable objects such as lists or dictionaries as default arguments.
- CWE: CWE-375
- Severity: Medium

## 10. Weak Cryptography
- Category: Security
- Description: Using weak or outdated cryptographic algorithms.
- CWE: CWE-327
- Severity: High

## 11. Missing Input Validation
- Category: Security
- Description: Accepting user input without proper validation.
- CWE: CWE-20
- Severity: Medium

## 12. Path Traversal
- Category: Security
- Description: Allowing user input to access files outside the intended directory.
- CWE: CWE-22
- Severity: High

## 13. Insecure Temporary File
- Category: Security
- Description: Creating temporary files without secure handling.
- CWE: CWE-377
- Severity: Medium

## 14. Missing Error Handling
- Category: Error Handling
- Description: Not handling possible runtime exceptions.
- CWE: CWE-755
- Severity: Medium

## 15. Infinite Loop
- Category: Logic
- Description: A loop that may never terminate because its condition is not updated correctly.
- CWE: CWE-835
- Severity: Medium
