from flask import Flask, url_for, redirect, request
app=Flask(__name__)
@app.route('/success/<name>')
def success(name):
    return f'Hello, {name}'

@app.route('/login',methods=['POST', 'GET'])
def login():
    if request.method == "POST":
        user=request.form['firstname']
        return redirect(url_for('success', name=user))
    else:
        user = request.args.get('firstname')
        return redirect(url_for('success', name=user))

if __name__ == '__main__':
    app.debug=True
    app.run()