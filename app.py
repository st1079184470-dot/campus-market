from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Item, Message, Report
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'campus_market_secret'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
db.init_app(app)

# ---------- 初始化函数（手动调用） ----------
def init_db():
    with app.app_context():
        db.create_all()
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin',
                         password_hash=generate_password_hash('123456'),
                         email='admin@school.edu',
                         role='admin')
            db.session.add(admin)
            db.session.commit()

# ---------- 路由 ----------
@app.route('/')
def index():
    items = Item.query.filter_by(status='正常').order_by(Item.created_at.desc()).all()
    return render_template('index.html', items=items)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email    = request.form['email']
        password = generate_password_hash(request.form['password'])
        if User.query.filter_by(username=username).first():
            flash('用户名已存在')
            return redirect(url_for('register'))
        user = User(username=username, password_hash=password, email=email)
        db.session.add(user)
        db.session.commit()
        flash('注册成功，请登录')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password_hash, password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            return redirect(url_for('index'))
        flash('用户名或密码错误')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/item/create', methods=['GET', 'POST'])
def create_item():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        title       = request.form['title']
        description = request.form['description']
        price       = float(request.form['price'])
        category    = request.form['category']
        image       = request.files['image']
        filename    = ''
        if image:
            filename = image.filename
            image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        item = Item(title=title, description=description, price=price,
                    category=category, image_url=filename, seller_id=session['user_id'])
        db.session.add(item)
        db.session.commit()
        flash('商品发布成功！')
        return redirect(url_for('index'))
    return render_template('create_item.html')

@app.route('/item/<int:item_id>')
def item_detail(item_id):
    item = Item.query.get_or_404(item_id)
    return render_template('item_detail.html', item=item)

@app.route('/message/send', methods=['POST'])
def send_message():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    content     = request.form['content']
    receiver_id = request.form['receiver_id']
    msg = Message(sender_id=session['user_id'], receiver_id=receiver_id, content=content)
    db.session.add(msg)
    db.session.commit()
    flash('私信已发送')
    return redirect(url_for('item_detail', item_id=request.form['item_id']))

@app.route('/admin')
def admin():
    if session.get('role') != 'admin':
        flash('无权访问')
        return redirect(url_for('index'))
    reports = Report.query.all()
    return render_template('admin.html', reports=reports)

@app.route('/admin/item/delete/<int:item_id>')
def delete_item(item_id):
    if session.get('role') != 'admin':
        return redirect(url_for('index'))
    item = Item.query.get_or_404(item_id)
    item.status = '已删除'
    Report.query.filter_by(item_id=item_id).update({'status': '已处理'})
    db.session.commit()
    flash('商品已删除')
    return redirect(url_for('admin'))

@app.route('/item/<int:item_id>/report', methods=['POST'])
def report_item(item_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    reason = request.form['reason']
    rep = Report(item_id=item_id, reporter_id=session['user_id'], reason=reason)
    db.session.add(rep)
    db.session.commit()
    flash('举报已提交，管理员将尽快处理')
    return redirect(url_for('item_detail', item_id=item_id))

@app.route('/messages')
def my_messages():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    # 我收到的
    received = Message.query.filter_by(receiver_id=session['user_id']).order_by(Message.created_at.desc()).all()
    # 我发出的
    sent = Message.query.filter_by(sender_id=session['user_id']).order_by(Message.created_at.desc()).all()
    return render_template('my_messages.html', received=received, sent=sent)

# ---------- 私信回复 ----------
@app.route('/message/reply', methods=['POST'])
def reply_message():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    content     = request.form['content']
    receiver_id = request.form['receiver_id']
    reply_to_id = request.form['reply_to_id']   # 原消息ID
    msg = Message(sender_id=session['user_id'],
                  receiver_id=receiver_id,
                  content=content,
                  reply_to_id=reply_to_id)
    db.session.add(msg)
    db.session.commit()
    flash('回复已发送')
    # 回到对话串页面
    return redirect(url_for('message_thread', msg_id=reply_to_id))


# ---------- 对话串页面 ----------
@app.route('/messages/thread/<int:msg_id>')
def message_thread(msg_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    root_msg = Message.query.get_or_404(msg_id)
    # 取所有回复（按时间正序）
    replies = Message.query.filter_by(reply_to_id=msg_id).order_by(Message.created_at).all()
    return render_template('message_thread.html', root=root_msg, replies=replies)
# ---------- 程序入口 ----------
if __name__ == '__main__':
    init_db()   # 手动初始化
    app.run(debug=True)