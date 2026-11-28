import bcrypt


hashed = bcrypt.hashpw("qwerty123".encode(), bcrypt.gensalt())
print(hashed)
print(bcrypt.checkpw("qwerty123".encode(), hashed))
print(bcrypt.checkpw("qwerty134".encode(), hashed))
