from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'user'
    id            = db.Column(db.Integer, primary_key=True)
    username      = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    email         = db.Column(db.String(120), unique=True, nullable=False)
    role          = db.Column(db.String(20), default='user')

class Item(db.Model):
    __tablename__ = 'item'
    id          = db.Column(db.Integer, primary_key=True)
    title       = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price       = db.Column(db.Float, nullable=False)
    image_url   = db.Column(db.String(200))
    category    = db.Column(db.String(50))
    seller_id   = db.Column(db.Integer, db.ForeignKey('user.id'))
    status      = db.Column(db.String(20), default='正常')
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)
    # ↓↓↓ 增加反向关系 ↓↓↓
    seller      = db.relationship('User', backref='items', lazy=True)

class Message(db.Model):
    __tablename__ = 'message'
    id          = db.Column(db.Integer, primary_key=True)
    sender_id   = db.Column(db.Integer, db.ForeignKey('user.id'))
    receiver_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    content     = db.Column(db.Text, nullable=False)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    # 外键反向关系（必须）
    sender   = db.relationship('User', foreign_keys=[sender_id], backref='sent_messages', lazy=True)
    receiver = db.relationship('User', foreign_keys=[receiver_id], backref='received_messages', lazy=True)

    # 回复功能字段 & 关系
    reply_to_id = db.Column(db.Integer, db.ForeignKey('message.id'), nullable=True)
    replies = db.relationship('Message', remote_side=[id], backref='parent', lazy=True)
class Report(db.Model):
    __tablename__ = 'report'
    id          = db.Column(db.Integer, primary_key=True)
    item_id     = db.Column(db.Integer, db.ForeignKey('item.id'))
    reporter_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    reason      = db.Column(db.String(200), nullable=False)
    status      = db.Column(db.String(20), default='待处理')
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)
    # ↓↓↓ 增加反向关系 ↓↓↓
    item   = db.relationship('Item', backref='reports', lazy=True)
    reporter = db.relationship('User', backref='reports', lazy=True)