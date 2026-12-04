

import sqlite3

from werkzeug.security import generate_password_hash

conn=sqlite3.Connection("rosla.db")
cursor = conn.cursor()
username = "admin"
password = "1234"

hashed_password = generate_password_hash(password)

try:
    cursor.execute('''
    INSERT INTO users(username, password, role)
    VALUES(?, ?, ?)
''', (username, hashed_password, 'admin'))

    conn.commit()
    print("Adminstrator account created succesfully")

except sqlite3.IntegrityError:
    print("Admin already exists")

finally:
    conn.close()