
# Backend Flask
from flask import Flask, render_template, request, redirect, url_for, flash, session
import os
import sqlite3
from werkzeug.utils import secure_filename
 
from werkzeug.security import generate_password_hash, check_password_hash
import uuid
from functools import wraps
 
app=Flask(__name__)
app.secret_key=os.environ.get('SECRET_KEY')
 
if not app.secret_key:
    raise RuntimeError("Please configure the SECRET_KEY environment variable")

#check wheter the user is logged in
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'username' not in session:
            flash('Please log in')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(required_role):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'username' not in session:
                flash("Please login first")
                return redirect(url_for('login'))
            if session.get('role') != required_role:
                flash("Access denied, you dont have permission.")
                return redirect(url_for('products'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def customer_login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'customer_id' not in session:
            flash('Please log in')
            return redirect(url_for('customer_login'))
        return f(*args, **kwargs)
    return decorated_function



#check wheter the user has the required role
 
DATABASE='rosla.db'

UPLOAD_FOLDER = os.path.join('static', 'uploads')

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

os.makedirs(UPLOAD_FOLDER,exist_ok=True)

def allowed_file(filename):
    return(
        '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
    )
 
def init_db():
    conn=sqlite3.connect(DATABASE)
    cursor=conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'staff'
        )
    ''')

    cursor.execute("PRAGMA table_info(users)")
    columns = [column[1] for column in cursor.fetchall()]

    #add role column to existing database

    if 'role' not in columns:
        cursor.execute('''
        ALTER TABLE users
        ADD COLUMN role TEXT NOT NULL DEFAULT 'staff'
''')

    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id TEXT UNIQUE NOT NULL,
        product_name TEXT UNIQUE NOT NULL,
        product_quantity NUMBER NOT NULL,
        product_price REAL NOT NULL,
        product_image TEXT

            )
        ''')
    cursor.execute("PRAGMA table_info(products)")
    columns = [column[1] for column in cursor.fetchall()]
    if 'product_image' not in columns:
        cursor.execute(
            'ALTER TABLE products ADD COLUMN product_image TEXT'
        )

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS customers(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id TEXT UNIQUE NOT NULL,
        full_name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        phone TEXT NOT NULL,
        address TEXT NOT NULL,
        password TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)
''')

    #create orders table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_number TEXT UNIQUE NOT NULL,
        customer_id TEXT NOT NULL,
        total_amount REAL NOT NULL,
        order_status TEXT NOT NULL DEFAULT 'Pending',
        payment_status TEXT NOT NULL DEFAULT 'Unpaid',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)
''')

    #create order_items table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS order_items(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id TEXT NOT NULL,
        product_name TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        unit_price REAL NOT NULL,
        subtotal REAL NOT NULL,
        FOREIGN KEY(order_id) REFERENCES orders(id))
''')
    conn.commit()
    conn.close()

    #create customer table

    
  
 
 
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET','POST'])
@login_required
@role_required('admin')
def register():
    if request.method=='POST':
        username=request.form['username'].strip()
        password=request.form['password']
        role = request.form.get('role', 'staff')
        
       
        if not username or not password:
            flash('Username and password are required')

        elif role not in ['admin', 'staff']:
            flash("Invalid user role")
        else:
            hashed_password=generate_password_hash(password)
            try:
                conn=sqlite3.connect(DATABASE)
                cursor=conn.cursor()
               
                cursor.execute(
                    '''
                    INSERT INTO users(username, password, role)
                    VALUES(?, ?, ?)
                    ''',
                    (username, hashed_password, role)
                )
                conn.commit()
                conn.close()
                flash('Registration successful, please login')
                return redirect(url_for('login'))
            except sqlite3.IntegrityError:
                conn.close()
                flash('Username already exists')
 
    return render_template('register.html')

@app.route('/customer_register', methods = ['GET', 'POST'])
def customer_register():
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        password = request.form.get('password', '')

        if not all([full_name, email, phone, address, password]):
            flash("All fields are required")
            return render_template('customer_register.html')

        if len(password) < 8:
            flash("Password must contain atleast 8 character")
            return render_template('customer_register.html')

        customer_id = str(uuid.uuid4())
        hashed_password = generate_password_hash(password)
        conn=sqlite3.connect(DATABASE)
        try:
            cursor = conn.cursor()
            cursor.execute('''
            INSERT INTO customers(customer_id, full_name, email, phone, address, password)
            VALUES(?, ?, ?, ?, ?, ?)
            ''',
            (customer_id, full_name, email, phone, address, hashed_password)
            )
            conn.commit()
            conn.close()
            flash('Registration successful, please login')
            return redirect(url_for('customer_login'))
        except sqlite3.IntegrityError:
            flash('Email address already exists')
        finally:
            conn.close()

    return render_template('customer_register.html')
        
 
@app.route('/login',methods=['GET','POST'])
def login():
    
    if request.method=='POST':
        username=request.form['username'].strip()
        password=request.form['password']
 
        conn=sqlite3.connect(DATABASE)
        cursor=conn.cursor()
        cursor.execute(
           # 'SELECT password FROM users WHERE username=?',
           # (username,)
           'SELECT username, password, role FROM users WHERE username=?',
           (username,)
        )
        user=cursor.fetchone()
        conn.close()
       
        if user and check_password_hash(user[1],password):
            #clear user session
            session.clear()

            #store user details in session
            session['username']=user[0]
            session['role'] = user[2]
            flash('login succesful')
            #redirect users based on role
            if user[2] == 'admin':
                return redirect(url_for('product'))
            elif user[2] == 'staff':
                return redirect(url_for('products'))
            else:
                session.clear()
                flash('Invalid user role')

            #session['username']=username
            #return redirect(url_for('product'))
        else:
            flash('Invalid username or password')
    return render_template("login.html")

@app.route('/customer_login', methods=['GET','POST'])
def customer_login():
    if request.method=='POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        try:
            conn=sqlite3.connect(DATABASE)
            cursor=conn.cursor()
            cursor.execute(
            'SELECT customer_id, full_name, email, password FROM customers WHERE email=?', (email,)
            )
            customer=cursor.fetchone()

        finally:
            conn.close()

        if customer and check_password_hash(customer[3], password):
            session.clear()
            session['customer_id'] = customer[0]
            session['customer_name'] = customer[1]
            session['customer_email'] = customer[2]
            session['account_type'] = 'customer'

            flash('login succesful')
            return redirect(url_for('customer_dashboard'))

        else:
            flash("Invalid email or password")
    return render_template("customer_login.html")



@app.route('/customers')
@login_required
@role_required('admin')

def customers():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    try:
        cursor = conn.cursor()

        cursor.execute('''
        SELECT id, customer_id, full_name, email, phone, address, created_at
        FROM customers
        ORDER BY id DESC
''')
        all_customers=cursor.fetchall()
    finally:
        conn.close()
    
    return render_template('customers.html', customers = all_customers)

@app.route('/delete_customer/<int:id>', methods= ['POST'])
@login_required
@role_required('admin')
def delete_customer(id):
    conn=sqlite3.connect(DATABASE)
    try:
        cursor=conn.cursor()
        cursor.execute('''
        DELETE FROM customers WHERE id = ?
        ''', (id,)
        )
        conn.commit()
        if cursor.rowcount:
            flash("Customer deleted succesfully")
        else:
            flash("Customer not found.")
    finally:
        conn.close()

    return redirect(url_for('customers'))


@app.route('/customer_dashboard')
@customer_login_required
def customer_dashboard():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    try:
        cursor=conn.cursor()
        cursor.execute('''
        SELECT * FROM customers
        WHERE customer_id = ?
        ''', (session['customer_id'],))
        customer=cursor.fetchone()
    finally:
        conn.close()

    if customer is None:
        session.clear()
        flash("No customers found with this ID.")
        return redirect(url_for('customer_login'))

    return render_template('customer_dashboard.html', customer =customer)



@app.route('/product.html')
@login_required
@role_required('admin')
def product():
   if 'username' not in session:
       return redirect(url_for('login'))
   return render_template("product.html")
 
 
@app.route('/add_product', methods=['POST'])
@login_required
@role_required('admin')
def add_product():
   if 'username' not in session:
       return redirect(url_for('login'))
   product_id = request.form.get('product_id', '').strip()
   product_name = request.form.get('product_name', '').strip()
   product_price = request.form.get('product_price', '').strip()
   product_quantity = request.form.get('product_quantity', '').strip()

   image = request.files.get('product_image')
 
   # Validate input
   if not all([product_id, product_name, product_price, product_quantity]):
    flash('All product fields are required')
    return redirect(url_for('product'))
 
   try:
    price = float(product_price)
    quantity = int(product_quantity)
    
    if price < 0 or quantity < 1:
        flash('Price must be non-negative and quantity must be at least 1')
        return redirect(url_for('products'))
 
   except ValueError:
    flash('Please enter a valid price and quantity')
    return redirect(url_for('products'))

   if not image or image.filename =='':
       flash('please select a product image')
       return redirect(url_for('product'))

   if not allowed_file(image.filename):
       flash('Only PNG, JPG, JPEG, GIF, WEBP images are allowed')
       return redirect(url_for('product'))

   extension = secure_filename(image.filename).rsplit('.', 1)[1].lower()
   image_filename = f"{uuid.uuid4().hex}.{extension}"

   image_path = os.path.join(
       app.config['UPLOAD_FOLDER'],
       image_filename
   )

   image.save(image_path)
   conn = sqlite3.connect(DATABASE)
   cursor = conn.cursor()
   try:
    cursor.execute('''
        INSERT INTO products(
            product_id,
            product_name,
            product_price,
            product_quantity,
            product_image
        )
        VALUES (?, ?, ?, ?, ?)
    ''', (product_id, product_name, price, quantity, image_filename))
    conn.commit()

    flash('Product successfully added to the database with the image!')
   except sqlite3.IntegrityError:
    if os.path.exists(image_path):
            os.remove(image_path)
    flash('Product ID already exists')
   except Exception:
    if os.path.exists(image_path):
            os.remove(image_path)
    flash('an error had occured')
    
   finally:
       conn.close()
 
   return redirect(url_for('product'))


@app.route('/customer_products')
@customer_login_required
def customer_products():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
 
    try:
        cursor = conn.cursor()
 
        cursor.execute('''
            SELECT
                product_id,
                product_name,
                product_price,
                product_quantity,
                product_image
            FROM products
            ORDER BY id DESC
        ''')
 
        all_products = cursor.fetchall()
 
    finally:
        conn.close()
 # comment
    return render_template(
        'customer_products.html',
        products=all_products
    )

@app.route('/update_customer/<int:id>', methods = ['GET', 'POST'])
@customer_login_required
def update_customer(id):
    conn=sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(
        'SELECT * FROM customers WHERE id = ?',(id,)
    )

    customer = cursor.fetchone()
    if customer is None:
        conn.close()
        return redirect(url_for('customer_register'))
    if request.method == 'POST':
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        if not all([phone, address]):
            flash('Please enter all your details again')
            conn.close()
            return redirect(url_for('update_customer', id=id))

        try:
            cursor.execute('''
                UPDATE customers
                SET phone=?,
                    address=?
                WHERE id=?
            ''', (phone, address, id))

            conn.commit()

            flash("Customer succesfully edited")
        except sqlite3.IntegrityError:
            flash('This user already exists with this')

        finally:
            conn.close()

        return redirect(url_for('customer_dashboard'))

    conn.close()

    return render_template('update_customer.html', customer=customer)

@app.route('/update_product/<int:id>', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def update_product(id):
    if 'username' not in session:
        return redirect(url_for('login'))
    conn=sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute(
        'SELECT * FROM products WHERE id=?', (id,)
    )

    product = cursor.fetchone()

    if product is None:
        conn.close()
        return redirect(url_for('products'))

    if request.method == 'POST':
        product_id = request.form.get('product_id', '').strip()
        product_name = request.form.get('product_name', '').strip()
        product_price = request.form.get('product_price', '').strip()
        product_quantity = request.form.get('product_quantity', '').strip()
        if not all([product_id, product_name, product_price, product_quantity]):
            flash('All product fields are required')
            conn.close()
            return redirect(url_for('update_product', id=id))

        try:
            price= float(product_price)
            quantity = int(product_quantity)

            if price < 0 or quantity < 1:
                flash("Price must be non-negative and quantity must be at least 1")
                conn.close()
                return redirect(url_for('update_product', id=id))

        except ValueError:
            flash("Please enter a valid price and quantity")
            conn.close()
            return redirect(url_for('update_product', id=id))

        try:
            cursor.execute('''
                UPDATE products
                SET product_id=?,
                    product_name=?,
                    product_price=?,
                    product_quantity=?
                WHERE id=?
            ''', (product_id, product_name, price, quantity, id))

            conn.commit()

            flash("product succesfully updated!")
        except sqlite3.IntegrityError:
            flash('product ID already exists')

        finally:
            conn.close()

        return redirect(url_for('products'))

    conn.close()

    return render_template('update_product.html', product=product)

@app.route('/delete_product/<int:id>', methods=['POST'])
@login_required
@role_required('admin')
def delete_product(id):
    conn=sqlite3.connect(DATABASE)
    try:
        cursor = conn.cursor()

        cursor.execute('SELECT product_image FROM products WHERE id=?',
                       (id,))

        product = cursor.fetchone()

        
        if product is None:
            flash("Product not found")
        else:
            cursor.execute(
                'DELETE FROM products WHERE id=?', 
                (id,)
            )
            conn.commit()

            if product[0]:
                image_path = os.path.join(
                    app.config['UPLOAD_FOLDER'],
                    product[0]
                )

                if os.path.exists(image_path):
                    os.remove(image_path)

            flash("Product succesfully deleted!")
    finally:
        conn.close()

    return redirect(url_for('products'))


# Display all products
@app.route('/products')
@login_required
def products():
 
   if 'username' not in session:
       return redirect(url_for('login'))
 
   conn = sqlite3.connect(DATABASE)
   conn.row_factory = sqlite3.Row
 
   cursor = conn.cursor()
 
   cursor.execute('''
       SELECT * FROM products
       ORDER BY id DESC
   ''')
 
   all_products = cursor.fetchall()
 
   conn.close()
 
   return render_template('displayallproducts.html', products=all_products)

@app.route('/add_to_cart/<product_id>', methods=['POST'])
@customer_login_required
def add_to_cart(product_id):
    # Implementation for adding product to cart
    try:
        quantity = int(request.form.get('quantity', 1))
        if quantity < 1:
            flash("Invalid product quantity")
            return redirect(url_for('customer_products'))
    except ValueError:
        flash("Invalid quantity value")
        return redirect(url_for('customer_products'))
    conn = sqlite3.connect(DATABASE)

    try:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT product_name, product_quantity
            FROM products
            WHERE product_id = ?
        ''', (product_id,))
        product = cursor.fetchone()

        if product is None:
            flash("Product not found")
            return redirect(url_for('customer_products'))
        elif quantity > product[1]:
            flash("Requested quantity exceeds available stock")
            return redirect(url_for('customer_products'))
        else:
            cart = session.get('cart', {})
            current_quantity = int(cart.get(product_id, 0))
            if current_quantity + quantity > product[1]:
                flash("Total quantity in cart exceeds available stock")
            else:
                cart[product_id] = current_quantity + quantity
                session['cart'] = cart
                flash("Added quantity to cart successfully")
                return redirect(url_for('customer_products'))

    finally:
        conn.close()
        return redirect(url_for('customer_products'))

@app.route('/customer_cart')
@customer_login_required
def customer_cart():
    cart = session.get('cart', {})
    cart_items = []
    total_amount = 0
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    try:
        cursor = conn.cursor()
        for product_id, quantity in cart.items():
            cursor.execute('''
                SELECT * FROM products WHERE product_id = ?
            ''', (product_id,))
            product = cursor.fetchone()
            if product is None:
                continue
            quantity = int(quantity)
            subtotal = product['product_price'] * quantity
            cart_items.append({
                'product_id': product['product_id'],
                'product_name': product['product_name'],
                'product_price': product['product_price'],
                'product_quantity': product['product_quantity'],
                'product_image': product['product_image'],
                'quantity': quantity,
                'subtotal': subtotal})
            total_amount += subtotal

    finally:
        conn.close()
    return render_template('customer_cart.html', cart_items=cart_items, total_amount=total_amount)

@app.route('/remove_from_cart/<product_id>', methods=['POST'])
@customer_login_required
def remove_from_cart(product_id):
    cart = session.get('cart', {})
    cart.pop(product_id, None)
    session['cart'] = cart
    flash("Item removed from cart")
    return redirect(url_for('customer_cart'))

@app.route('/checkout', methods=['POST'])
@customer_login_required
def checkout():
    # Implementation for checkout process
    cart = session.get('cart', {})
    if not cart:
        flash("Your cart is empty")
        return redirect(url_for('customer_cart'))
    conn = sqlite3.connect(DATABASE)
    try:
        cursor = conn.cursor()
        cursor.execute('BEGIN IMMEDIATE')

        order_items = []
        total_amount = 0
        for product_id, quantity in cart.items():
            quantity = int(quantity)
            if quantity < 1:
                raise ValueError("Invalid product quantity in cart")
            cursor.execute('''
                SELECT product_name, product_price, product_quantity
                FROM products
                WHERE product_id = ?
            ''', (product_id,))
            product = cursor.fetchone()
            if product is None:
                raise ValueError("Product not found in database")
            if quantity > product[2]:
                raise ValueError("Requested quantity exceeds available stock")
            subtotal=product[1] * quantity
            total_amount += subtotal
            order_items.append({
                'product_id': product_id,
                'product_name': product[0],
                'quantity': quantity,
                'unit_price': product[1],
                'subtotal': subtotal
            })

        #create the oder
        order_number = 'ROS-'+uuid.uuid4().hex[:10].upper()

        cursor.execute('''
            INSERT INTO orders(order_number, customer_id, total_amount)
            VALUES (?, ?, ?)
        ''', (order_number, session['customer_id'], total_amount))

        order_id = cursor.lastrowid
        for item in order_items:
            cursor.execute('''
                UPDATE products
                SET product_quantity = product_quantity - ?
                WHERE product_id = ?
                AND product_quantity >= ?
            ''', (item['quantity'], item['product_id'], item['quantity']))

            if cursor.rowcount != 1:
                raise ValueError(f"Insufficient stock for product {item['product_name']}")
            cursor.execute('''
            INSERT INTO order_items(order_id, product_id, product_name, quantity, unit_price, subtotal)
            VALUES (?, ?, ?, ?, ?, ?)
            ''', (order_id, item['product_id'], item['product_name'], item['quantity'], item['unit_price'], item['subtotal']))
        conn.commit()
        session.pop('cart', None)
        flash("Order placed successfully")
        return redirect(url_for('order_confirmation', order_number=order_number))
    except (ValueError, sqlite3.Error):
        conn.rollback()
        app.logger.exception('checkout failed')
        flash("Unable to collect your order, please try again")
        return redirect(url_for('customer_cart'))
    finally:
        conn.close()
    



@app.route('/logout')
def logout():
    session.clear()
    #
    # session.pop('username',None)
    flash('You have been logged out')
    return redirect(url_for('login'))

@app.route('/customer_logout')
def customer_logout():
    session.clear()

    flash("You have been logged out")
    return redirect(url_for('customer_login'))


 
if __name__=='__main__':
    init_db()
    app.run(debug=True)
 