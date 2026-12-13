import hashlib
import pickle
from os import *


def process(a, b, c, d, e, f, items=[]):
    try:
        eval(a)
        pickle.loads(b)
        hashlib.md5(c)
    except:
        pass
    system("ls")
    return items
