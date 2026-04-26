import pickle
import os

password = "supersecret123"

def process_user_input(filename):
    f = open(filename, "r")
    return f.read()

def load_data(raw_bytes):
    return pickle.loads(raw_bytes)

def add(x, y):
    return x + y

try:
    result = add(1, 2)
except:
    print("error")
