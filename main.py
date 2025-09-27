from datetime import datetime
from flask import Flask, request, jsonify, abort
from flask_sqlalchemy import SQLAlchemy
from marshmallow import fields, ValidationError
from marshmallow_sqlalchemy import SQLAlchemyAutoSchema, auto_field

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///ecommerce.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

#Models
class Category(db.Model):
    __tablename__ = 'categories'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    description = db.Column(db.String(500), nullable=True)

    products = db.relationship('Product', back_populates='category', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Category {self.name}>'

class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.String(1000), nullable=True)
    price = db.Column(db.Float, nullable=False)
    stock = db.Column(db.Integer, default=0)

    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    category = db.relationship('Category', back_populates='products')

    def __repr__(self):
        return f'<Product {self.name}>'

class Client(db.Model):
    __tablename__ = 'clients'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(200), nullable=False, unique=True)
    phone = db.Column(db.String(30), nullable=True)
    address = db.Column(db.String(500), nullable=True)

    orders = db.relationship('Order', back_populates='client', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Client {self.email}>'

class Order(db.Model):
    __tablename__ = 'orders'
    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(50), default='pending')
    total = db.Column(db.Float, default=0.0)

    client_id = db.Column(db.Integer, db.ForeignKey('clients.id'), nullable=False)
    client = db.relationship('Client', back_populates='orders')

    items = db.relationship('OrderItem', back_populates='order', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Order {self.id} - {self.status}>'

class OrderItem(db.Model):
    __tablename__ = 'order_items'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)

    quantity = db.Column(db.Integer, nullable=False, default=1)
    unit_price = db.Column(db.Float, nullable=False)  # price at time of order

    order = db.relationship('Order', back_populates='items')
    product = db.relationship('Product')

    def __repr__(self):
        return f'<OrderItem order={self.order_id} product={self.product_id} qty={self.quantity}>'

# Schemas (Marshmallow)
class CategorySchema(SQLAlchemyAutoSchema):
    class Meta:
        model = Category
        load_instance = True
        include_relationships = True
        sqla_session = db.session

    id = auto_field(dump_only=True)
    name = auto_field(required=True)
    description = auto_field()

class ProductSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = Product
        load_instance = True
        include_fk = True
        sqla_session = db.session

    id = auto_field(dump_only=True)
    name = auto_field(required=True)
    description = auto_field()
    price = auto_field(required=True)
    stock = auto_field()
    category_id = auto_field()

class ClientSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = Client
        load_instance = True
        sqla_session = db.session

    id = auto_field(dump_only=True)
    name = auto_field(required=True)
    email = auto_field(required=True)
    phone = auto_field()
    address = auto_field()

class OrderItemSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = OrderItem
        load_instance = True
        include_fk = True
        sqla_session = db.session

    id = auto_field(dump_only=True)
    product_id = auto_field(required=True)
    quantity = auto_field(required=True)
    unit_price = auto_field(dump_only=True)

class OrderSchema(SQLAlchemyAutoSchema):
    class Meta:
        model = Order
        load_instance = True
        include_relationships = True
        include_fk = True
        sqla_session = db.session

    id = auto_field(dump_only=True)
    created_at = auto_field(dump_only=True)
    status = auto_field()
    total = auto_field(dump_only=True)
    client_id = auto_field(required=True)
    items = fields.List(fields.Nested(OrderItemSchema))

category_schema = CategorySchema()
categories_schema = CategorySchema(many=True)
product_schema = ProductSchema()
products_schema = ProductSchema(many=True)
client_schema = ClientSchema()
clients_schema = ClientSchema(many=True)
order_schema = OrderSchema()
orders_schema = OrderSchema(many=True)

# Helpers
def handle_validation_error(fn):
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ValidationError as err:
            return jsonify({'errors': err.messages}), 400
    wrapper.__name__ = fn.__name__
    return wrapper

@app.route('/categories', methods=['GET'])
def list_categories():
    categories = Category.query.all()
    return categories_schema.jsonify(categories)

@app.route('/categories/<int:cat_id>', methods=['GET'])
def get_category(cat_id):
    cat = Category.query.get_or_404(cat_id)
    return category_schema.jsonify(cat)

@app.route('/categories', methods=['POST'])
@handle_validation_error
def create_category():
    payload = request.get_json() or {}
    cat = category_schema.load(payload)
    db.session.add(cat)
    db.session.commit()
    return category_schema.jsonify(cat), 201

@app.route('/categories/<int:cat_id>', methods=['PUT'])
@handle_validation_error
def update_category(cat_id):
    cat = Category.query.get_or_404(cat_id)
    payload = request.get_json() or {}
    cat.name = payload.get('name', cat.name)
    cat.description = payload.get('description', cat.description)
    db.session.commit()
    return category_schema.jsonify(cat)

@app.route('/categories/<int:cat_id>', methods=['DELETE'])
def delete_category(cat_id):
    cat = Category.query.get_or_404(cat_id)
    db.session.delete(cat)
    db.session.commit()
    return jsonify({'message': 'deleted'}), 204

@app.route('/products', methods=['GET'])
def list_products():
    # simple filters: ?category_id=&q=
    q = request.args.get('q')
    category_id = request.args.get('category_id')
    qs = Product.query
    if category_id:
        qs = qs.filter_by(category_id=category_id)
    if q:
        qs = qs.filter(Product.name.ilike(f"%{q}%"))
    products = qs.all()
    return products_schema.jsonify(products)

@app.route('/products/<int:product_id>', methods=['GET'])
def get_product(product_id):
    p = Product.query.get_or_404(product_id)
    return product_schema.jsonify(p)

@app.route('/products', methods=['POST'])
@handle_validation_error
def create_product():
    payload = request.get_json() or {}
    p = product_schema.load(payload)
    db.session.add(p)
    db.session.commit()
    return product_schema.jsonify(p), 201

@app.route('/products/<int:product_id>', methods=['PUT'])
@handle_validation_error
def update_product(product_id):
    p = Product.query.get_or_404(product_id)
    payload = request.get_json() or {}
    p.name = payload.get('name', p.name)
    p.description = payload.get('description', p.description)
    p.price = payload.get('price', p.price)
    p.stock = payload.get('stock', p.stock)
    p.category_id = payload.get('category_id', p.category_id)
    db.session.commit()
    return product_schema.jsonify(p)

@app.route('/products/<int:product_id>', methods=['DELETE'])
def delete_product(product_id):
    p = Product.query.get_or_404(product_id)
    db.session.delete(p)
    db.session.commit()
    return jsonify({'message': 'deleted'}), 204

@app.route('/clients', methods=['GET'])
def list_clients():
    clients = Client.query.all()
    return clients_schema.jsonify(clients)

@app.route('/clients/<int:client_id>', methods=['GET'])
def get_client(client_id):
    c = Client.query.get_or_404(client_id)
    return client_schema.jsonify(c)

@app.route('/clients', methods=['POST'])
@handle_validation_error
def create_client():
    payload = request.get_json() or {}
    c = client_schema.load(payload)
    db.session.add(c)
    db.session.commit()
    return client_schema.jsonify(c), 201

@app.route('/clients/<int:client_id>', methods=['PUT'])
@handle_validation_error
def update_client(client_id):
    c = Client.query.get_or_404(client_id)
    payload = request.get_json() or {}
    c.name = payload.get('name', c.name)
    c.email = payload.get('email', c.email)
    c.phone = payload.get('phone', c.phone)
    c.address = payload.get('address', c.address)
    db.session.commit()
    return client_schema.jsonify(c)

@app.route('/clients/<int:client_id>', methods=['DELETE'])
def delete_client(client_id):
    c = Client.query.get_or_404(client_id)
    db.session.delete(c)
    db.session.commit()
    return jsonify({'message': 'deleted'}), 204

@app.route('/orders', methods=['GET'])
def list_orders():
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return orders_schema.jsonify(orders)

@app.route('/orders/<int:order_id>', methods=['GET'])
def get_order(order_id):
    o = Order.query.get_or_404(order_id)
    return order_schema.jsonify(o)

@app.route('/orders', methods=['POST'])
@handle_validation_error
def create_order():
    payload = request.get_json() or {}
    client_id = payload.get('client_id')
    items = payload.get('items', [])
    if not client_id:
        return jsonify({'error': 'client_id is required'}), 400
    client = Client.query.get(client_id)
    if not client:
        return jsonify({'error': 'client not found'}), 404

    if not items or not isinstance(items, list):
        return jsonify({'error': 'items must be a non-empty list'}), 400

    order = Order(client=client)
    total = 0.0
    for it in items:
        product_id = it.get('product_id')
        qty = int(it.get('quantity', 1))
        if qty <= 0:
            return jsonify({'error': 'quantity must be >= 1'}), 400
        product = Product.query.get(product_id)
        if not product:
            return jsonify({'error': f'product {product_id} not found'}), 404
        # optional: check stock
        if product.stock is not None and product.stock < qty:
            return jsonify({'error': f'not enough stock for product {product.id}'}), 400
        unit_price = float(product.price)
        item_total = unit_price * qty
        total += item_total
        order_item = OrderItem(product=product, quantity=qty, unit_price=unit_price)
        order.items.append(order_item)
        # reduce stock
        if product.stock is not None:
            product.stock -= qty

    order.total = round(total, 2)
    db.session.add(order)
    db.session.commit()
    return order_schema.jsonify(order), 201

@app.route('/orders/<int:order_id>', methods=['PUT'])
def update_order_status(order_id):
    o = Order.query.get_or_404(order_id)
    payload = request.get_json() or {}
    status = payload.get('status')
    if status:
        o.status = status
        db.session.commit()
    return order_schema.jsonify(o)

@app.route('/orders/<int:order_id>', methods=['DELETE'])
def delete_order(order_id):
    o = Order.query.get_or_404(order_id)
    # when deleting order, restore stock
    for it in o.items:
        if it.product and it.product.stock is not None:
            it.product.stock += it.quantity
    db.session.delete(o)
    db.session.commit()
    return jsonify({'message': 'deleted'}), 204

@app.route('/bootstrap', methods=['POST'])
def bootstrap_data():
    # create some sample categories, products, clients if DB empty
    if Category.query.first():
        return jsonify({'message': 'already bootstrapped'}), 400

    cat1 = Category(name='Electronics', description='Electronic gadgets')
    cat2 = Category(name='Books', description='Books and magazines')

    p1 = Product(name='Wireless Mouse', description='Ergonomic mouse', price=19.99, stock=50, category=cat1)
    p2 = Product(name='Mechanical Keyboard', description='RGB keyboard', price=79.99, stock=20, category=cat1)
    p3 = Product(name='Python 101', description='Learn Python', price=29.99, stock=100, category=cat2)

    c1 = Client(name='Alice', email='alice@example.com', phone='+123', address='Street 1')
    c2 = Client(name='Bob', email='bob@example.com')

    db.session.add_all([cat1, cat2, p1, p2, p3, c1, c2])
    db.session.commit()
    return jsonify({'message': 'bootstrapped'}), 201

@app.errorhandler(404)
def not_found(e):
    return jsonify({'error': 'not found'}), 404

@app.errorhandler(400)
def bad_request(e):
    return jsonify({'error': 'bad request'}), 400

if __name__ == '__main__':
    db.create_all()
    app.run(debug=True)
