from flask import Flask
app=Flask(__name__)
@app.route('/')
def sayhello():
    return 'hello'

@app.route('/<one>add<two>')
def add(one, two):
    return f"{one}+{two} = {float(one)+float(two)}"

if __name__ =='__main__':
    app.debug=True
    app.run()