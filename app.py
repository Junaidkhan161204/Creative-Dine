import os
from flask import send_file

from reportlab.pdfgen import canvas
from werkzeug.utils import secure_filename
from flask import Flask, render_template, request, redirect, url_for, flash
from models import db, User, Recipe
from models import (
    db,
    User,
    Recipe,
    Comment,
    Favorite
)

from flask_login import (
    LoginManager,
    login_user,
    logout_user,
    login_required,
    current_user
)

from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

app.config['SECRET_KEY'] = 'secretkey'

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'

app.config['UPLOAD_FOLDER'] = 'static/uploads'

db.init_app(app)

# LOGIN MANAGER
login_manager = LoginManager()

login_manager.init_app(app)

login_manager.login_view = 'login'


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# CREATE DATABASE
with app.app_context():
    db.create_all()


# HOME PAGE
@app.route('/')
def home():
    return render_template('index.html')


# REGISTER
@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        username = request.form['username']

        email = request.form['email']

        password = generate_password_hash(
            request.form['password']
        )

        role = request.form['role']

        user = User(
            username=username,
            email=email,
            password=password,
            role=role
        )

        db.session.add(user)

        db.session.commit()

        flash('Registration Successful')

        return redirect(url_for('login'))

    return render_template('register.html')


# LOGIN
@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']

        password = request.form['password']

        user = User.query.filter_by(
            email=email
        ).first()

        if user and check_password_hash(
            user.password,
            password
        ):

            login_user(user)

            return redirect(url_for('dashboard'))

        else:
            flash('Invalid Email or Password')

    return render_template('login.html')


# DASHBOARD
# DASHBOARD
@app.route('/dashboard')
@login_required
def dashboard():

    recipes = Recipe.query.all()

    total_recipes = Recipe.query.count()

    total_users = User.query.count()

    total_comments = Comment.query.count()

    total_favorites = Favorite.query.count()

    return render_template(
        'dashboard.html',
        recipes=recipes,
        total_recipes=total_recipes,
        total_users=total_users,
        total_comments=total_comments,
        total_favorites=total_favorites
    )
# ADD RECIPE
@app.route('/add_recipe', methods=['GET', 'POST'])
@login_required
def add_recipe():
    if request.method == 'POST':

        title = request.form['title']

        ingredients = request.form['ingredients']

        steps = request.form['steps']

        allergy = request.form['allergy']

        category = request.form['category']

        rating = request.form['rating']

        image = request.files['image']

        filename = secure_filename(image.filename)

        image.save(os.path.join(
            app.config['UPLOAD_FOLDER'],
            filename
        ))

        recipe = Recipe(
            title=title,
            ingredients=ingredients,
            steps=steps,
            allergy=allergy,
            category=category,
            rating=rating,
            image=filename
        )

        db.session.add(recipe)

        db.session.commit()

        flash('Recipe Added Successfully')

        return redirect(url_for('dashboard'))

    return render_template('add_recipe.html')

# EDIT RECIPE
@app.route('/edit_recipe/<int:id>',
           methods=['GET', 'POST'])
@login_required
def edit_recipe(id):

    recipe = Recipe.query.get_or_404(id)

    if request.method == 'POST':

        recipe.title = request.form['title']

        recipe.ingredients = request.form['ingredients']

        recipe.steps = request.form['steps']

        recipe.allergy = request.form['allergy']

        db.session.commit()

        flash('Recipe Updated Successfully')

        return redirect(url_for('dashboard'))

    return render_template(
        'edit_recipe.html',
        recipe=recipe
    )


# DELETE RECIPE
@app.route('/delete_recipe/<int:id>')
@login_required
def delete_recipe(id):

    recipe = Recipe.query.get_or_404(id)

    db.session.delete(recipe)

    db.session.commit()

    flash('Recipe Deleted Successfully')

    return redirect(url_for('dashboard'))


# VIEW RECIPE
@app.route('/recipe/<int:id>')
@login_required
def recipe_detail(id):

    recipe = Recipe.query.get_or_404(id)

    comments = Comment.query.filter_by(
        recipe_id=id
    ).all()

    return render_template(
        'recipe_detail.html',
        recipe=recipe,
        comments=comments
    )

# PROFILE PAGE
@app.route('/profile')
@login_required
def profile():

    return render_template(
        'profile.html',
        user=current_user
    )


# LOGOUT
@app.route('/logout')
@login_required
def logout():

    logout_user()

    return redirect(url_for('login'))

# ADD COMMENT
@app.route('/add_comment/<int:recipe_id>',
           methods=['POST'])
@login_required
def add_comment(recipe_id):

    text = request.form['text']

    comment = Comment(
        text=text,
        recipe_id=recipe_id
    )

    db.session.add(comment)

    db.session.commit()

    flash('Comment Added')

    return redirect(
        url_for(
            'recipe_detail',
            id=recipe_id
        )
    )

# DOWNLOAD PDF
@app.route('/download_pdf/<int:id>')
@login_required
def download_pdf(id):

    recipe = Recipe.query.get_or_404(id)

    pdf_name = f"recipe_{id}.pdf"

    c = canvas.Canvas(pdf_name)

    c.setFont("Helvetica-Bold", 20)

    c.drawString(100, 800, recipe.title)

    c.setFont("Helvetica", 12)

    c.drawString(
        100,
        760,
        f"Category: {recipe.category}"
    )

    c.drawString(
        100,
        730,
        f"Allergy: {recipe.allergy}"
    )

    c.drawString(
        100,
        700,
        f"Rating: {recipe.rating}/5"
    )

    c.drawString(
        100,
        650,
        "Ingredients:"
    )

    c.drawString(
        120,
        620,
        recipe.ingredients[:100]
    )

    c.drawString(
        100,
        570,
        "Preparation Steps:"
    )

    c.drawString(
        120,
        540,
        recipe.steps[:150]
    )

    c.save()

    return send_file(
        pdf_name,
        as_attachment=True
    )

# ADD TO FAVORITES
@app.route('/favorite/<int:recipe_id>')
@login_required
def favorite(recipe_id):

    existing = Favorite.query.filter_by(
        user_id=current_user.id,
        recipe_id=recipe_id
    ).first()

    # CHECK IF ALREADY FAVORITED
    if existing:

        flash('Already In Favorites')

    else:

        fav = Favorite(
            user_id=current_user.id,
            recipe_id=recipe_id
        )

        db.session.add(fav)

        db.session.commit()

        flash('Recipe Added To Favorites')

    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    app.run(debug=True, use_reloader=False)