from flask import Flask
from database import init_db
from routes.auth import auth_bp
from routes.cave import cave_bp
from routes.stock import stock_bp
from routes.communaute import communaute_bp

app = Flask(__name__)
app.secret_key = 'macave_secret_key_session'

# Enregistrement des Blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(cave_bp)
app.register_blueprint(stock_bp)
app.register_blueprint(communaute_bp)

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)