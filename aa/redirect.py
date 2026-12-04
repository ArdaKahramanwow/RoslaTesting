from flask import Flask, url_for, redirect
app=Flask(__name__)
@app.route('/')
def sayhello():
    return 'hello!'

@app.route('/<name>')

def sayhi(name):
    return f'hi, {name}'

@app.route('/panel/<salutation>')
def saysomething(salutation):
    if salutation == 'guest':
        return redirect(url_for('sayhello'))
    else:
        return redirect(url_for('sayhi', name=salutation))

if __name__ == '__main__':
    app.debug=True
    app.run()
