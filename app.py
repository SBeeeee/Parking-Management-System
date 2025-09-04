from flask import Flask, render_template, request, redirect, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///parking.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False


db = SQLAlchemy()
db.init_app(app)
app.app_context().push()

# ----------------------- MODELS -----------------------

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)

class ParkingLot(db.Model):
    __tablename__ = 'parking_lots'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    address = db.Column(db.String(200))
    pincode = db.Column(db.String(6))
    price = db.Column(db.Float, nullable=False)
    total_spots = db.Column(db.Integer, nullable=False)
    spots = db.relationship('ParkingSpot', backref='lot', cascade="all, delete")

class ParkingSpot(db.Model):
    __tablename__ = 'parking_spots'
    id = db.Column(db.Integer, primary_key=True)
    lot_id = db.Column(db.Integer, db.ForeignKey('parking_lots.id'), nullable=False)
    status = db.Column(db.String(1), default='A')  # A = Available, O = Occupied
    reservations = db.relationship('Reservation', backref='spot', lazy=True)

class Reservation(db.Model):
    __tablename__ = 'reservations'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    spot_id = db.Column(db.Integer, db.ForeignKey('parking_spots.id'))
    start_time = db.Column(db.DateTime, default=datetime.utcnow)
    end_time = db.Column(db.DateTime, nullable=True)
    cost = db.Column(db.Float, nullable=True)
    vehicle_number = db.Column(db.String(20), nullable=True)
    vehicle_model = db.Column(db.String(50), nullable=True)
    user = db.relationship('User', backref='reservations')

db.create_all()

# ----------------------- HELPERS -----------------------

def calculate_parking_cost(start_time, end_time, lot_price_per_hour):
    time_delta = end_time - start_time
    total_seconds = time_delta.total_seconds()
    hours = total_seconds / 3600
    hours_rounded = max(1, int(hours + 0.999))  # charge at least 1 hour, round up
    return round(hours_rounded * lot_price_per_hour, 2)

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'username' not in session:
            return redirect('/login')
        return f(*args, **kwargs)
    return wrapper

def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'username' not in session or not session.get('is_admin'):
            return redirect('/login')
        return f(*args, **kwargs)
    return wrapper

# ----------------------- ROUTES -----------------------

@app.route('/')
def default():
    return render_template("landing.html")

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template("login.html")
    else:
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and user.password == password:
            session['username'] = username
            session['is_admin'] = user.is_admin
            return redirect(f'/dashboard/{username}')
        error = "Invalid credentials"
        return render_template("login.html", error=error)

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'GET':
        return render_template('signup.html')
    else:
        username = request.form.get('username')
        password = request.form.get('password')
        user_exists = User.query.filter_by(username=username).first()
        if user_exists:
            return redirect('/signup')
        new_user = User(username=username, password=password)
        db.session.add(new_user)
        db.session.commit()
        return redirect('/login')

@app.route('/dashboard')
@login_required
def dashboard_redirect():
    return redirect(f'/dashboard/{session["username"]}')

@app.route('/dashboard/<string:user>')
@login_required
def dashboard(user):
    if session['username'] != user:
        return redirect(f'/dashboard/{session["username"]}')

    user_obj = User.query.filter_by(username=user).first()
    if not user_obj:
        return redirect('/login')

    if user_obj.is_admin:
        lots = ParkingLot.query.all()
        return render_template('admin_dashboard.html', username=user, lots=lots)
    else:
        reservations = Reservation.query.filter_by(user_id=user_obj.id).all()
        return render_template('user_dashboard.html', username=user, reservations=reservations)

@app.route('/add_lot', methods=['GET', 'POST'])
@admin_required
def add_lot():
    if request.method == 'GET':
        return render_template('add_parking_lot.html')
    else:
        name = request.form.get('name')
        address = request.form.get('address')
        pincode = request.form.get('pincode')
        price = float(request.form.get('price'))
        total_spots = int(request.form.get('total_spots'))

        new_lot = ParkingLot(name=name, address=address, pincode=pincode, price=price, total_spots=total_spots)
        db.session.add(new_lot)
        db.session.commit()

        for _ in range(total_spots):
            db.session.add(ParkingSpot(lot_id=new_lot.id))
        db.session.commit()

        return redirect(f'/dashboard/{session["username"]}')

@app.route('/edit_lot/<int:lot_id>', methods=['GET', 'POST'])
@admin_required
def edit_lot(lot_id):
    lot = ParkingLot.query.get_or_404(lot_id)
    if request.method == 'GET':
        return render_template('edit_parking_lot.html', lot=lot)
    else:
        lot.name = request.form.get('name')
        lot.address = request.form.get('address')
        lot.pincode = request.form.get('pincode')
        lot.price = float(request.form.get('price'))
        db.session.commit()
        return redirect(f'/dashboard/{session["username"]}')

@app.route('/view_spots/<int:lot_id>')
@admin_required
def view_spots(lot_id):
    lot = ParkingLot.query.get_or_404(lot_id)

    for spot in lot.spots:
        if spot.status == 'O':
            active_reservation = next((r for r in spot.reservations if not r.end_time), None)
            if active_reservation:
                delta = datetime.utcnow() - active_reservation.start_time
                hours = round(delta.total_seconds() / 3600, 2)
                current_cost = round(max(1, int(hours + 0.999)) * lot.price, 2)
                active_reservation.hours_elapsed = hours
                active_reservation.current_cost = current_cost

    return render_template('view_parking_spots.html', lot=lot)

@app.route('/reservation_history_admin')
@admin_required
def reservation_history_admin():
    reservations = Reservation.query.all()
    return render_template('reservation_history_admin.html', reservations=reservations)

@app.route('/admin_report')
@admin_required
def admin_report():
    lots = ParkingLot.query.all()
    lot_names = []
    spots_available = []

    for lot in lots:
        lot_names.append(lot.name)
        count = ParkingSpot.query.filter_by(lot_id=lot.id, status='A').count()
        spots_available.append(count)

    return render_template('admin_report.html', lot_names=lot_names, spots_available=spots_available)

@app.route('/user_report/<string:username>')
@login_required
def user_report(username):
    if session['username'] != username:
        return redirect(f'/dashboard/{session["username"]}')

    user = User.query.filter_by(username=username).first()
    if not user:
        return redirect('/login')

    reservations = Reservation.query.filter_by(user_id=user.id).all()
    usage_data = {}

    for res in reservations:
        if res.end_time:
            lot = ParkingLot.query.join(ParkingSpot).filter(ParkingSpot.id == res.spot_id).first()
            if lot:
                hours = round((res.end_time - res.start_time).total_seconds() / 3600, 2)
                usage_data[lot.name] = usage_data.get(lot.name, 0) + hours

    return render_template('user_report.html',
                           username=username,
                           usage_labels=list(usage_data.keys()),
                           usage_hours=list(usage_data.values()))

@app.route('/release/<int:reservation_id>', methods=['POST'])
@login_required
def release_reservation(reservation_id):
    reservation = Reservation.query.get_or_404(reservation_id)
    user = User.query.filter_by(username=session['username']).first()
    if reservation.user_id != user.id or reservation.end_time:
        return redirect(f'/dashboard/{session["username"]}')

    reservation.end_time = datetime.utcnow()
    spot = ParkingSpot.query.get(reservation.spot_id)
    lot = ParkingLot.query.get(spot.lot_id)
    reservation.cost = calculate_parking_cost(reservation.start_time, reservation.end_time, lot.price)
    spot.status = 'A'
    db.session.commit()

    return redirect(f'/dashboard/{session["username"]}')

@app.route('/book', methods=['GET', 'POST'])
@login_required
def book_slot():
    user_obj = User.query.filter_by(username=session['username']).first()
    if request.method == 'GET':
        lots = ParkingLot.query.all()
        return render_template('book_slot.html', lots=lots)

    lot_id = int(request.form.get('lot_id'))
    vehicle_number = request.form.get('vehicle_number')
    vehicle_model = request.form.get('vehicle_model')

    lot = ParkingLot.query.get_or_404(lot_id)
    spot = ParkingSpot.query.filter_by(lot_id=lot_id, status='A').first()

    if not spot:
        return render_template('book_slot.html', lots=ParkingLot.query.all(),
                               error='No available spots in the selected lot!')

    spot.status = 'O'
    reservation = Reservation(
        user_id=user_obj.id,
        spot_id=spot.id,
        start_time=datetime.utcnow(),
        end_time=None,
        cost=None,
        vehicle_number=vehicle_number,
        vehicle_model=vehicle_model
    )
    db.session.add(reservation)
    db.session.commit()

    return redirect(f'/dashboard/{session["username"]}')

@app.route('/view_users')
@admin_required
def view_users():
    users = User.query.all()
    return render_template('view_users.html', users=users)

@app.route('/delete_lot/<int:lot_id>', methods=['POST'])
@admin_required
def delete_lot(lot_id):
    lot = ParkingLot.query.get_or_404(lot_id)
    if ParkingSpot.query.filter_by(lot_id=lot_id, status='O').count() > 0:
        return render_template('admin_dashboard.html', username=session['username'],
                               lots=ParkingLot.query.all(),
                               error='Cannot delete. Some spots are currently occupied.')

    db.session.delete(lot)
    db.session.commit()
    return redirect(f'/dashboard/{session["username"]}')

# ----------------------- BOOTSTRAP ADMIN -----------------------

def create_auto_admin():
    if_exists = User.query.filter_by(is_admin=True).first()
    if not if_exists:
        admin = User(username='admin', password='passadmin', is_admin=True)
        db.session.add(admin)
        db.session.commit()

# ----------------------- MAIN -----------------------

if __name__ == "__main__":
    create_auto_admin()
    app.run(debug=True)
