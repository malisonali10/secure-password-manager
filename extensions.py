from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_wtf.csrf import CSRFProtect
from flask_session import Session

db = SQLAlchemy()
bcrypt = Bcrypt()
csrf = CSRFProtect()
server_session = Session()
