
import os
import subprocess
import pickle

password = "mysecret123"

def calculate(value, divisor=0):
    try:
        result = value / divisor
    except:
        result = 0
    return result

def run_code(user_input):
    eval(user_input)

def run_command(command):
    subprocess.run(command, shell=True)

def load_data(data):
    return pickle.loads(data)

def get_user(user_id):
    query = "SELECT * FROM users WHERE id = " + user_id
    cursor.execute(query)
