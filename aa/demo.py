from flask import Flask
app=Flask(__name__)
@app.route('/hi/<name>')
def hello(name):
    return 'Hello %s!'% name
if __name__ == '__main__':
    app.debug=True
    app.run()
