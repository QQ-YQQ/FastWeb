from flask import Flask, render_template, request, redirect, url_for, session, flash
import pandas as pd
import os
import base64
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

# 配置
EXCEL_FILE = 'users.xlsx'
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# 确保上传目录存在
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def init_excel():
    """初始化Excel文件，如果不存在则创建"""
    if not os.path.exists(EXCEL_FILE):
        df = pd.DataFrame(columns=['username', 'password', 'avatar'])
        # 添加一个示例用户
        df.loc[0] = ['admin', 'admin123', '']
        df.to_excel(EXCEL_FILE, index=False)

# def read_users():
#     """从Excel读取用户数据"""
#     return pd.read_excel(EXCEL_FILE)

def read_users():
    """从Excel读取用户数据"""
    df = pd.read_excel(EXCEL_FILE)
    # 确保avatar列是字符串类型，将NaN转换为空字符串
    df['avatar'] = df['avatar'].fillna('').astype(str)
    return df

def save_users(df):
    """保存用户数据到Excel"""
    df.to_excel(EXCEL_FILE, index=False)

def save_avatar(file):
    """保存头像文件并返回文件名"""
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        # 添加时间戳避免文件名冲突
        import time
        timestamp = str(int(time.time()))
        name, ext = os.path.splitext(filename)
        filename = f"{name}_{timestamp}{ext}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        return filename
    return None

@app.route('/')
def index():
    if 'username' in session:
        return redirect(url_for('profile'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        df = read_users()
        user = df[(df['username'] == username) & (df['password'] == password)]
        
        if not user.empty:
            session['username'] = username
            session['user_id'] = user.index[0]
            flash('登录成功!', 'success')
            return redirect(url_for('profile'))
        else:
            flash('用户名或密码错误!', 'error')
    
    return render_template('login.html')

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    df = read_users()
    user_id = session['user_id']
    user_data = df.loc[user_id]
    
    if request.method == 'POST':
        # 处理头像上传
        if 'avatar' in request.files:
            file = request.files['avatar']
            if file and file.filename != '':
                filename = save_avatar(file)
                if filename:
                    df.at[user_id, 'avatar'] = filename
                    save_users(df)
                    flash('头像更新成功!', 'success')
                else:
                    flash('不支持的文件格式!', 'error')
        
        # 处理密码修改
        if 'new_password' in request.form and request.form['new_password']:
            new_password = request.form['new_password']
            df.at[user_id, 'password'] = new_password
            save_users(df)
            flash('密码更新成功!', 'success')
    
    return render_template('profile.html', 
                          username=session['username'],
                          avatar=user_data['avatar'])

@app.route('/logout')
def logout():
    session.pop('username', None)
    session.pop('user_id', None)
    flash('您已成功退出登录!', 'info')
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        df = read_users()
        
        # 检查用户名是否已存在
        if username in df['username'].values:
            flash('用户名已存在!', 'error')
            return render_template('register.html')
        
        # 添加新用户
        new_user = pd.DataFrame({
            'username': [username],
            'password': [password],
            'avatar': ['']
        })
        df = pd.concat([df, new_user], ignore_index=True)
        save_users(df)
        
        flash('注册成功! 请登录。', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

if __name__ == '__main__':
    init_excel()
    app.run(debug=False,host="0.0.0.0",port=80)