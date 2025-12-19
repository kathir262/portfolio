#!/usr/bin/env python3
"""
Enhanced Portfolio with Resumes, Art Gallery, and Role Links
Complete solution with file uploads and management
"""

import os
import json
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import Flask, render_template_string, request, redirect, url_for, session, flash, send_file, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import base64

app = Flask(__name__)
app.config['SECRET_KEY'] = 'portfolio-secret-key-2024-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///portfolio.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Allowed file extensions
ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg', 'gif', 'webp'}

# Create upload directories
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'resumes'), exist_ok=True)
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'gallery'), exist_ok=True)
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'profile'), exist_ok=True)

db = SQLAlchemy(app)

# Database Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class PortfolioContent(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    role = db.Column(db.String(50), nullable=False)
    section = db.Column(db.String(50), nullable=False)
    title = db.Column(db.String(200))
    content = db.Column(db.Text)
    image_url = db.Column(db.String(500))
    tags = db.Column(db.String(500))
    order_index = db.Column(db.Integer, default=0)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Resume(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    role = db.Column(db.String(50), unique=True, nullable=False)  # uxui, artist, marketing, aiml
    filename = db.Column(db.String(200))
    original_name = db.Column(db.String(200))
    file_size = db.Column(db.Integer)  # Size in bytes
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class GalleryImage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200))
    description = db.Column(db.Text)
    filename = db.Column(db.String(200))
    category = db.Column(db.String(100))  # character, landscape, concept, etc.
    tags = db.Column(db.String(500))
    order_index = db.Column(db.Integer, default=0)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

class RoleLink(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    role = db.Column(db.String(50), nullable=False)  # uxui, artist, marketing, aiml
    title = db.Column(db.String(200))
    url = db.Column(db.String(500))
    icon = db.Column(db.String(50))  # font-awesome icon class
    order_index = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Initialize database
with app.app_context():
    db.create_all()
    # Create default admin user if not exists
    if not User.query.filter_by(username='admin').first():
        admin = User(
            username='admin',
            password=generate_password_hash('admin123'),
            is_admin=True
        )
        db.session.add(admin)
        db.session.commit()
        print("Default admin created: username='admin', password='admin123'")

# Helper functions
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_content(role, section, default=""):
    content = PortfolioContent.query.filter_by(role=role, section=section).first()
    return content.content if content else default

def get_projects(role):
    return PortfolioContent.query.filter(
        PortfolioContent.role == role,
        PortfolioContent.section.like('project_%')
    ).order_by(PortfolioContent.order_index).all()

def get_resume(role):
    return Resume.query.filter_by(role=role).first()

def get_gallery_images(limit=None):
    query = GalleryImage.query.order_by(GalleryImage.order_index, GalleryImage.uploaded_at.desc())
    if limit:
        query = query.limit(limit)
    return query.all()

def get_role_links(role):
    return RoleLink.query.filter_by(role=role).order_by(RoleLink.order_index).all()

def format_file_size(size_bytes):
    """Convert bytes to human readable format"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.1f} MB"

# Routes
@app.route('/')
def index():
    """Main portfolio page - default to UX/UI"""
    return redirect('/role/uxui')

@app.route('/role/<role>')
def role_page(role):
    """Portfolio page for specific role"""
    valid_roles = ['uxui', 'artist', 'marketing', 'aiml']
    if role not in valid_roles:
        return redirect('/role/uxui')
    
    template = '''
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Kathiravan Portfolio</title>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
        <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700&display=swap" rel="stylesheet">
        <style>
            :root {
                --primary: #7c73ff;
                --secondary: #5d55e6;
                --dark: #1a1d2e;
                --darker: #121525;
                --light: #e8e9fa;
                --accent: #ff6b8b;
                --card: #242738;
                --shadow: 0 10px 30px rgba(0,0,0,0.25);
                --transition: all 0.3s ease;
            }
            
            * { margin: 0; padding: 0; box-sizing: border-box; }
            
            body {
                font-family: 'Poppins', sans-serif;
                background: var(--darker);
                color: var(--light);
                min-height: 100vh;
            }
            
            .container {
                max-width: 1200px;
                margin: 0 auto;
                padding: 0 20px;
            }
            
            /* Admin Panel */
            .admin-panel {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                padding: 1rem 0;
                color: white;
            }
            
            .admin-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
            }
            
            .admin-btn {
                background: rgba(255,255,255,0.2);
                color: white;
                padding: 8px 16px;
                border-radius: 50px;
                text-decoration: none;
                font-size: 0.9rem;
                border: 1px solid rgba(255,255,255,0.3);
                margin-left: 10px;
                transition: var(--transition);
            }
            
            .admin-btn:hover {
                background: rgba(255,255,255,0.3);
                transform: translateY(-2px);
            }
            
            /* Header */
            header {
                background: rgba(26, 29, 46, 0.95);
                backdrop-filter: blur(10px);
                padding: 1.5rem 0;
                position: sticky;
                top: 0;
                z-index: 100;
                border-bottom: 1px solid rgba(255,255,255,0.1);
            }
            
            .header-content {
                display: flex;
                justify-content: space-between;
                align-items: center;
                flex-wrap: wrap;
                gap: 1rem;
            }
            
            .logo {
                font-size: 1.8rem;
                font-weight: 700;
                color: var(--primary);
                text-decoration: none;
                display: flex;
                align-items: center;
                gap: 10px;
            }
            
            .logo span { color: var(--accent); }
            
            .logo-icon {
                background: var(--primary);
                color: white;
                width: 40px;
                height: 40px;
                border-radius: 10px;
                display: flex;
                align-items: center;
                justify-content: center;
                font-size: 1.2rem;
            }
            
            /* Role Switcher */
            .role-switcher {
                display: flex;
                gap: 10px;
                flex-wrap: wrap;
            }
            
            .role-btn {
                padding: 10px 20px;
                background: var(--card);
                border: 2px solid rgba(124,115,255,0.2);
                color: var(--light);
                border-radius: 50px;
                cursor: pointer;
                transition: var(--transition);
                font-weight: 500;
                display: flex;
                align-items: center;
                gap: 8px;
            }
            
            .role-btn.active {
                background: linear-gradient(135deg, var(--primary), var(--accent));
                border-color: transparent;
                transform: translateY(-2px);
                box-shadow: var(--shadow);
            }
            
            .role-btn:hover:not(.active) {
                border-color: var(--primary);
                background: rgba(124,115,255,0.1);
            }
            
            /* Hero Section */
            .hero {
                padding: 4rem 0;
                text-align: center;
                position: relative;
                overflow: hidden;
            }
            
            .hero::before {
                content: '';
                position: absolute;
                top: -50%;
                left: -50%;
                width: 200%;
                height: 200%;
                background: radial-gradient(circle, rgba(124,115,255,0.1) 0%, transparent 70%);
                z-index: -1;
            }
            
            .profile-img {
                width: 180px;
                height: 180px;
                border-radius: 50%;
                object-fit: cover;
                border: 6px solid rgba(124,115,255,0.3);
                margin-bottom: 1.5rem;
                box-shadow: var(--shadow);
            }
            
            .hero h1 {
                font-size: 2.5rem;
                margin-bottom: 1rem;
                background: linear-gradient(90deg, var(--primary), var(--accent));
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }
            
            .hero p {
                font-size: 1.2rem;
                color: #b0b2d0;
                max-width: 700px;
                margin: 0 auto 2rem;
            }
            
            /* Share Button */
            .share-btn-container {
                margin-top: 1.5rem;
                display: flex;
                justify-content: center;
                gap: 10px;
            }
            
            .share-btn {
                padding: 12px 24px;
                background: rgba(54, 209, 220, 0.2);
                color: var(--light);
                border: 2px solid #36d1dc;
                border-radius: 10px;
                text-decoration: none;
                display: flex;
                align-items: center;
                gap: 10px;
                transition: var(--transition);
                font-weight: 500;
                cursor: pointer;
            }
            
            .share-btn:hover {
                background: #36d1dc;
                transform: translateY(-3px);
                box-shadow: 0 10px 20px rgba(54, 209, 220, 0.3);
            }
            
            /* Role Actions */
            .role-actions {
                display: flex;
                justify-content: center;
                gap: 15px;
                margin-top: 2rem;
                flex-wrap: wrap;
            }
            
            .action-btn {
                padding: 12px 24px;
                background: rgba(124,115,255,0.2);
                color: var(--light);
                border: 2px solid var(--primary);
                border-radius: 10px;
                text-decoration: none;
                display: flex;
                align-items: center;
                gap: 10px;
                transition: var(--transition);
                font-weight: 500;
            }
            
            .action-btn:hover {
                background: var(--primary);
                transform: translateY(-3px);
                box-shadow: 0 10px 20px rgba(124,115,255,0.3);
            }
            
            .action-btn.resume {
                background: rgba(255,107,139,0.2);
                border-color: var(--accent);
            }
            
            .action-btn.resume:hover {
                background: var(--accent);
            }
            
            .action-btn.gallery {
                background: rgba(54,209,220,0.2);
                border-color: #36d1dc;
            }
            
            .action-btn.gallery:hover {
                background: #36d1dc;
            }
            
            /* Content Sections */
            .content-section {
                display: none;
                padding: 2rem 0 4rem;
            }
            
            .content-section.active {
                display: block;
                animation: fadeIn 0.5s;
            }
            
            @keyframes fadeIn {
                from { opacity: 0; transform: translateY(20px); }
                to { opacity: 1; transform: translateY(0); }
            }
            
            /* Bio Section */
            .bio-section {
                background: var(--card);
                border-radius: 20px;
                padding: 2.5rem;
                margin-bottom: 3rem;
                box-shadow: var(--shadow);
                border: 1px solid rgba(255,255,255,0.1);
            }
            
            .bio-text h2 {
                font-size: 2rem;
                margin-bottom: 1.5rem;
                color: var(--light);
                display: flex;
                align-items: center;
                gap: 10px;
            }
            
            .bio-text p {
                color: #b0b2d0;
                margin-bottom: 1rem;
                line-height: 1.6;
            }
            
            .skills {
                display: flex;
                flex-wrap: wrap;
                gap: 10px;
                margin-top: 1.5rem;
            }
            
            .skill-tag {
                background: rgba(124,115,255,0.2);
                color: var(--primary);
                padding: 8px 16px;
                border-radius: 50px;
                font-size: 0.9rem;
                border: 1px solid rgba(124,115,255,0.3);
            }
            
            /* Portfolio Grid */
            .portfolio-grid {
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
                gap: 2rem;
                margin-top: 2rem;
            }
            
            .portfolio-item {
                background: var(--card);
                border-radius: 15px;
                overflow: hidden;
                box-shadow: var(--shadow);
                transition: var(--transition);
                border: 1px solid rgba(255,255,255,0.1);
            }
            
            .portfolio-item:hover {
                transform: translateY(-10px);
                box-shadow: 0 20px 40px rgba(0,0,0,0.3);
            }
            
            .portfolio-img {
                width: 100%;
                height: 200px;
                object-fit: cover;
            }
            
            .portfolio-content {
                padding: 1.5rem;
            }
            
            .portfolio-content h3 {
                font-size: 1.3rem;
                margin-bottom: 0.5rem;
                color: var(--light);
            }
            
            .portfolio-content p {
                color: #b0b2d0;
                font-size: 0.95rem;
                margin-bottom: 1rem;
            }
            
            .portfolio-tags {
                display: flex;
                flex-wrap: wrap;
                gap: 8px;
            }
            
            .tag {
                background: rgba(255,255,255,0.1);
                color: #b0b2d0;
                padding: 4px 12px;
                border-radius: 50px;
                font-size: 0.8rem;
            }
            
            /* Role Links Section */
            .links-section {
                margin-top: 3rem;
            }
            
            .links-grid {
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
                gap: 1.5rem;
                margin-top: 1.5rem;
            }
            
            .link-card {
                background: var(--card);
                border-radius: 15px;
                padding: 1.5rem;
                text-decoration: none;
                color: var(--light);
                border: 1px solid rgba(255,255,255,0.1);
                transition: var(--transition);
                display: flex;
                align-items: center;
                gap: 15px;
            }
            
            .link-card:hover {
                border-color: var(--primary);
                transform: translateY(-5px);
                box-shadow: 0 10px 20px rgba(124,115,255,0.2);
            }
            
            .link-icon {
                width: 50px;
                height: 50px;
                background: rgba(124,115,255,0.2);
                border-radius: 10px;
                display: flex;
                align-items: center;
                justify-content: center;
                font-size: 1.5rem;
                color: var(--primary);
            }
            
            .link-content h3 {
                font-size: 1.1rem;
                margin-bottom: 5px;
            }
            
            .link-content span {
                color: #b0b2d0;
                font-size: 0.9rem;
            }
            
            /* Contact Section */
            .contact-section {
                background: var(--card);
                border-radius: 20px;
                padding: 2.5rem;
                margin-top: 3rem;
                text-align: center;
                box-shadow: var(--shadow);
                border: 1px solid rgba(255,255,255,0.1);
            }
            
            .contact-links {
                display: flex;
                justify-content: center;
                flex-wrap: wrap;
                gap: 1rem;
                margin-top: 2rem;
            }
            
            .contact-link {
                display: flex;
                align-items: center;
                gap: 10px;
                padding: 12px 24px;
                background: rgba(255,255,255,0.05);
                border-radius: 10px;
                color: var(--light);
                text-decoration: none;
                border: 1px solid rgba(255,255,255,0.1);
                transition: var(--transition);
            }
            
            .contact-link:hover {
                background: rgba(124,115,255,0.2);
                border-color: var(--primary);
                transform: translateY(-3px);
            }
            
            /* Footer */
            footer {
                text-align: center;
                padding: 2rem 0;
                margin-top: 3rem;
                color: #8a8ca8;
                border-top: 1px solid rgba(255,255,255,0.1);
            }
            
            .footer-credit {
                margin-top: 1rem;
                font-size: 0.9rem;
                color: #7c73ff;
                font-style: italic;
            }
            
            /* Section Titles */
            .section-title {
                font-size: 2rem;
                text-align: center;
                margin-bottom: 2rem;
                color: var(--light);
                position: relative;
            }
            
            .section-title:after {
                content: '';
                position: absolute;
                width: 60px;
                height: 4px;
                background: var(--primary);
                bottom: -10px;
                left: 50%;
                transform: translateX(-50%);
                border-radius: 2px;
            }
            
            /* Responsive */
            @media (max-width: 768px) {
                .header-content { flex-direction: column; }
                .role-switcher { width: 100%; justify-content: center; }
                .portfolio-grid { grid-template-columns: 1fr; }
                .hero h1 { font-size: 2rem; }
                .bio-section, .contact-section { padding: 1.5rem; }
                .links-grid { grid-template-columns: 1fr; }
                .role-actions { flex-direction: column; align-items: center; }
                .action-btn { width: 100%; max-width: 300px; justify-content: center; }
                .share-btn { width: 100%; max-width: 300px; justify-content: center; }
            }
            
            /* Messages */
            .alert {
                padding: 1rem;
                border-radius: 10px;
                margin-bottom: 1.5rem;
                background: rgba(255,255,255,0.05);
                border: 1px solid rgba(255,255,255,0.1);
                border-left: 4px solid var(--primary);
            }
            
            .alert-success {
                border-left-color: #4CAF50;
                color: #4CAF50;
            }
            
            .alert-error {
                border-left-color: var(--accent);
                color: var(--accent);
            }
            
            /* Toast Notification */
            .toast {
                position: fixed;
                bottom: 20px;
                right: 20px;
                background: var(--primary);
                color: white;
                padding: 1rem 1.5rem;
                border-radius: 10px;
                box-shadow: var(--shadow);
                z-index: 1000;
                display: flex;
                align-items: center;
                gap: 10px;
                animation: slideIn 0.3s ease;
                transform: translateX(0);
            }
            
            @keyframes slideIn {
                from { transform: translateX(100%); }
                to { transform: translateX(0); }
            }
            
            .toast.hide {
                animation: slideOut 0.3s ease;
                transform: translateX(100%);
            }
            
            @keyframes slideOut {
                from { transform: translateX(0); }
                to { transform: translateX(100%); }
            }
        </style>
    </head>
    <body>
        <!-- Admin Panel -->
        {% if session.user_id and session.is_admin %}
        <div class="admin-panel">
            <div class="container">
                <div class="admin-header">
                    <div><i class="fas fa-cog"></i> Admin Panel</div>
                    <div>
                        <a href="/admin" class="admin-btn"><i class="fas fa-tachometer-alt"></i> Dashboard</a>
                        <a href="/logout" class="admin-btn"><i class="fas fa-sign-out-alt"></i> Logout</a>
                    </div>
                </div>
            </div>
        </div>
        {% endif %}
        
        <header>
            <div class="container">
                <div class="header-content">
                    <a href="/" class="logo">
                        <div class="logo-icon">
                            <i class="fas fa-user"></i>
                        </div>
                        Kathiravan<span>Portfolio</span>
                    </a>
                    <div class="role-switcher">
                        <a href="/role/uxui" class="role-btn {% if role == 'uxui' %}active{% endif %}">
                            <i class="fas fa-palette"></i> UX/UI
                        </a>
                        <a href="/role/artist" class="role-btn {% if role == 'artist' %}active{% endif %}">
                            <i class="fas fa-paint-brush"></i> Digital Art
                        </a>
                        <a href="/role/marketing" class="role-btn {% if role == 'marketing' %}active{% endif %}">
                            <i class="fas fa-chart-line"></i> Marketing
                        </a>
                        <a href="/role/aiml" class="role-btn {% if role == 'aiml' %}active{% endif %}">
                            <i class="fas fa-robot"></i> AI/ML
                        </a>
                    </div>
                </div>
            </div>
        </header>
        
        <section class="hero">
            <div class="container">
                <img src="{{ get_content(role, 'profile_image', 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?ixlib=rb-4.0.3&auto=format&fit=crop&w=774&q=80') }}" 
                     alt="Profile" class="profile-img">
                <h1 id="role-title">{{ get_content(role, 'name', 'Kathiravan') }}</h1>
                <p id="role-subtitle">{{ get_content(role, 'title', role_titles[role]) }}</p>
                
                <!-- Share Button -->
                <div class="share-btn-container">
                    <button class="share-btn" id="share-btn">
                        <i class="fas fa-share-alt"></i> Share This Portfolio
                    </button>
                </div>
                
                <!-- Role Actions -->
                <div class="role-actions" id="role-actions">
                    <a href="/resume/{{ role }}" class="action-btn resume" id="resume-btn">
                        <i class="fas fa-file-pdf"></i> Download Resume
                    </a>
                    <a href="/gallery" class="action-btn gallery" id="gallery-btn">
                        <i class="fas fa-images"></i> View Art Gallery
                    </a>
                </div>
            </div>
        </section>
        
        <!-- Content Section -->
        <section id="content-section" class="content-section active">
            <div class="container">
                <div class="bio-section">
                    <div class="bio-text">
                        <h2><i class="{{ role_icons[role] }}"></i> {{ role_names[role] }}</h2>
                        <p>{{ get_content(role, 'bio_line1', role_bios[role]['line1']) }}</p>
                        <p>{{ get_content(role, 'bio_line2', role_bios[role]['line2']) }}</p>
                        <div class="skills">
                            {% set skills = get_content(role, 'skills', role_skills[role]) %}
                            {% for skill in skills.split(',') %}
                            <span class="skill-tag">{{ skill.strip() }}</span>
                            {% endfor %}
                        </div>
                    </div>
                </div>
                
                {% if role == 'artist' %}
                <!-- Artist Gallery Preview -->
                <div class="links-section">
                    <h2 class="section-title">Featured Artwork</h2>
                    <div class="portfolio-grid">
                        {% for image in get_gallery_images(3) %}
                        <div class="portfolio-item">
                            <img src="/uploads/gallery/{{ image.filename }}" alt="{{ image.title }}" class="portfolio-img">
                            <div class="portfolio-content">
                                <h3>{{ image.title }}</h3>
                                <p>{{ image.description[:100] }}{% if image.description|length > 100 %}...{% endif %}</p>
                                {% if image.tags %}
                                <div class="portfolio-tags">
                                    {% for tag in image.tags.split(',') %}
                                    <span class="tag">{{ tag.strip() }}</span>
                                    {% endfor %}
                                </div>
                                {% endif %}
                            </div>
                        </div>
                        {% endfor %}
                    </div>
                    <div style="text-align: center; margin-top: 2rem;">
                        <a href="/gallery" class="action-btn gallery">
                            <i class="fas fa-images"></i> View Full Gallery
                        </a>
                    </div>
                </div>
                {% else %}
                <!-- Projects Section -->
                <h2 class="section-title">Featured Projects</h2>
                <div class="portfolio-grid">
                    {% for project in get_projects(role) %}
                    <div class="portfolio-item">
                        <img src="{{ project.image_url or default_images[role] }}" 
                             alt="{{ project.title }}" class="portfolio-img">
                        <div class="portfolio-content">
                            <h3>{{ project.title }}</h3>
                            <p>{{ project.content }}</p>
                            <div class="portfolio-tags">
                                {% if project.tags %}
                                {% for tag in project.tags.split(',') %}
                                <span class="tag">{{ tag.strip() }}</span>
                                {% endfor %}
                                {% endif %}
                            </div>
                        </div>
                    </div>
                    {% else %}
                    <div class="portfolio-item">
                        <img src="{{ default_images[role] }}" alt="Project" class="portfolio-img">
                        <div class="portfolio-content">
                            <h3>{{ default_projects[role]['title'] }}</h3>
                            <p>{{ default_projects[role]['description'] }}</p>
                            <div class="portfolio-tags">
                                {% for tag in default_projects[role]['tags'] %}
                                <span class="tag">{{ tag }}</span>
                                {% endfor %}
                            </div>
                        </div>
                    </div>
                    {% endfor %}
                </div>
                {% endif %}
                
                <!-- Role Links Section -->
                <div class="links-section">
                    <h2 class="section-title">{{ role_names[role] }} Resources</h2>
                    <div class="links-grid" id="{{ role }}-links">
                        {% for link in get_role_links(role) %}
                        <a href="{{ link.url }}" target="_blank" class="link-card">
                            <div class="link-icon">
                                <i class="{{ link.icon or 'fas fa-link' }}"></i>
                            </div>
                            <div class="link-content">
                                <h3>{{ link.title }}</h3>
                                <span>{{ link.url|truncate(30) }}</span>
                            </div>
                        </a>
                        {% endfor %}
                    </div>
                </div>
            </div>
        </section>
        
        <section class="contact-section">
            <div class="container">
                <h2 class="section-title">Get In Touch</h2>
                <p>{{ get_content('general', 'contact_text', 'Interested in collaborating? Reach out through any of these channels.') }}</p>
                <div class="contact-links">
                    <a href="mailto:{{ get_content('general', 'email', 'kathiravan@portfolio.com') }}" class="contact-link">
                        <i class="fas fa-envelope"></i> Email
                    </a>
                    <a href="{{ get_content('general', 'linkedin', 'https://linkedin.com/in/kathiravan') }}" class="contact-link">
                        <i class="fab fa-linkedin"></i> LinkedIn
                    </a>
                    <a href="{{ get_content('general', 'github', 'https://github.com/kathiravan') }}" class="contact-link">
                        <i class="fab fa-github"></i> GitHub
                    </a>
                </div>
            </div>
        </section>
        
        <footer>
            <div class="container">
                <p>&copy; {{ datetime.utcnow().year }} Kathiravan Portfolio. All rights reserved.</p>
                <div class="footer-credit">Redesigned by Kathir</div>
            </div>
        </footer>
        
        <!-- Toast Notification -->
        <div class="toast" id="toast" style="display: none;">
            <i class="fas fa-check-circle"></i>
            <span id="toast-message">Link copied to clipboard!</span>
        </div>
        
        <script>
            document.addEventListener('DOMContentLoaded', function() {
                const shareBtn = document.getElementById('share-btn');
                const toast = document.getElementById('toast');
                const toastMessage = document.getElementById('toast-message');
                
                // Share functionality
                shareBtn.addEventListener('click', function() {
                    const currentUrl = window.location.href;
                    
                    // Try using the Web Share API first
                    if (navigator.share) {
                        navigator.share({
                            title: 'Kathiravan Portfolio - {{ role_names[role] }}',
                            text: 'Check out my {{ role_names[role] }} portfolio',
                            url: currentUrl
                        }).catch(console.error);
                    } else {
                        // Fallback: Copy to clipboard
                        navigator.clipboard.writeText(currentUrl).then(function() {
                            showToast('Link copied to clipboard!');
                        }).catch(function() {
                            // Last resort: Show URL in alert
                            alert('Share this link:\n\n' + currentUrl);
                        });
                    }
                });
                
                function showToast(message) {
                    toastMessage.textContent = message;
                    toast.style.display = 'flex';
                    
                    setTimeout(function() {
                        toast.classList.add('hide');
                        setTimeout(function() {
                            toast.style.display = 'none';
                            toast.classList.remove('hide');
                        }, 300);
                    }, 3000);
                }
            });
        </script>
    </body>
    </html>
    '''
    
    # Role-specific data
    role_data = {
        'uxui': {
            'name': 'UX/UI Designer',
            'icon': 'fas fa-palette',
            'title': 'Creative UX/UI Designer with 5+ years of experience',
            'bios': {
                'line1': 'I specialize in creating intuitive, user-centered digital experiences that balance aesthetic appeal with functional design.',
                'line2': 'My process involves user research, wireframing, prototyping, and usability testing to ensure the final product delivers both beauty and functionality.'
            },
            'skills': 'User Research, Wireframing, Prototyping, UI Design, Figma, Adobe XD, Usability Testing',
            'default_image': 'https://images.unsplash.com/photo-1551650975-87deedd944c3?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80',
            'default_project': {
                'title': 'FinTech Dashboard Redesign',
                'description': 'Complete redesign of a financial dashboard focusing on data visualization and user experience.',
                'tags': ['Figma', 'User Testing', 'Data Visualization']
            }
        },
        'artist': {
            'name': 'Digital Artist',
            'icon': 'fas fa-paint-brush',
            'title': 'Digital Artist specializing in character design and visual storytelling',
            'bios': {
                'line1': 'I create immersive digital artwork that blends traditional artistic principles with cutting-edge technology.',
                'line2': 'With expertise in both 2D and 3D digital art, I bring imaginative worlds to life through meticulous attention to detail.'
            },
            'skills': 'Digital Painting, Character Design, Concept Art, Photoshop, Procreate, Blender, Illustration',
            'default_image': 'https://images.unsplash.com/photo-1541961017774-22349e4a1262?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80',
            'default_project': {
                'title': 'Fantasy Character Series',
                'description': 'A collection of fantasy characters created for a role-playing game.',
                'tags': ['Character Design', 'Digital Painting', 'Fantasy']
            }
        },
        'marketing': {
            'name': 'Digital Marketing',
            'icon': 'fas fa-chart-line',
            'title': 'Digital Marketing Specialist driving growth through data-driven strategies',
            'bios': {
                'line1': 'I develop and execute data-driven marketing strategies that drive growth and engagement across digital channels.',
                'line2': 'My approach combines creative storytelling with analytical rigor to deliver measurable results and ROI.'
            },
            'skills': 'SEO, Content Strategy, Social Media, Google Analytics, PPC Advertising, Email Marketing, Conversion Optimization',
            'default_image': 'https://images.unsplash.com/photo-1460925895917-afdab827c52f?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80',
            'default_project': {
                'title': 'E-commerce Growth Strategy',
                'description': 'Developed and executed a comprehensive digital marketing strategy for an e-commerce brand.',
                'tags': ['SEO', 'Social Media', 'Conversion Optimization']
            }
        },
        'aiml': {
            'name': 'AI/ML Specialist',
            'icon': 'fas fa-robot',
            'title': 'AI/ML Specialist developing innovative machine learning solutions',
            'bios': {
                'line1': 'I develop innovative artificial intelligence and machine learning solutions that solve complex business problems.',
                'line2': 'My work focuses on creating ethical, transparent AI solutions that deliver practical value.'
            },
            'skills': 'Machine Learning, Neural Networks, NLP, Computer Vision, Python, TensorFlow, Data Science',
            'default_image': 'https://images.unsplash.com/photo-1555949963-aa79dcee981c?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80',
            'default_project': {
                'title': 'Predictive Analytics Platform',
                'description': 'Built a machine learning platform for predictive analytics in the healthcare sector.',
                'tags': ['Machine Learning', 'Python', 'Data Science']
            }
        }
    }
    
    return render_template_string(
        template,
        role=role,
        role_names={k: v['name'] for k, v in role_data.items()},
        role_icons={k: v['icon'] for k, v in role_data.items()},
        role_titles={k: v['title'] for k, v in role_data.items()},
        role_bios={k: v['bios'] for k, v in role_data.items()},
        role_skills={k: v['skills'] for k, v in role_data.items()},
        default_images={k: v['default_image'] for k, v in role_data.items()},
        default_projects={k: v['default_project'] for k, v in role_data.items()},
        get_content=get_content,
        get_projects=get_projects,
        get_resume=get_resume,
        get_gallery_images=get_gallery_images,
        get_role_links=get_role_links,
        datetime=datetime
    )

# Gallery Page
@app.route('/gallery')
def gallery():
    """Digital Art Gallery Page"""
    images = get_gallery_images()
    
    template = '''
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Digital Art Gallery - Kathiravan Portfolio</title>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
        <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700&display=swap" rel="stylesheet">
        <style>
            :root {
                --primary: #7c73ff;
                --secondary: #5d55e6;
                --dark: #1a1d2e;
                --darker: #121525;
                --light: #e8e9fa;
                --accent: #ff6b8b;
                --card: #242738;
                --shadow: 0 10px 30px rgba(0,0,0,0.25);
                --transition: all 0.3s ease;
            }
            
            * { margin: 0; padding: 0; box-sizing: border-box; }
            
            body {
                font-family: 'Poppins', sans-serif;
                background: var(--darker);
                color: var(--light);
                min-height: 100vh;
            }
            
            .container {
                max-width: 1400px;
                margin: 0 auto;
                padding: 0 20px;
            }
            
            /* Header */
            header {
                background: rgba(26, 29, 46, 0.95);
                backdrop-filter: blur(10px);
                padding: 1rem 0;
                position: sticky;
                top: 0;
                z-index: 1000;
                border-bottom: 1px solid rgba(255,255,255,0.1);
            }
            
            .header-content {
                display: flex;
                justify-content: space-between;
                align-items: center;
                flex-wrap: wrap;
                gap: 1rem;
            }
            
            .logo {
                font-size: 1.5rem;
                font-weight: 700;
                color: var(--primary);
                text-decoration: none;
                display: flex;
                align-items: center;
                gap: 10px;
            }
            
            .logo span { color: var(--accent); }
            
            .logo-icon {
                background: var(--primary);
                color: white;
                width: 40px;
                height: 40px;
                border-radius: 10px;
                display: flex;
                align-items: center;
                justify-content: center;
                font-size: 1.2rem;
            }
            
            .nav-links {
                display: flex;
                gap: 1rem;
                flex-wrap: wrap;
            }
            
            .nav-link {
                padding: 8px 16px;
                color: var(--light);
                text-decoration: none;
                border-radius: 50px;
                transition: var(--transition);
                display: flex;
                align-items: center;
                gap: 8px;
            }
            
            .nav-link:hover {
                background: rgba(124,115,255,0.1);
            }
            
            .nav-link.active {
                background: var(--primary);
                color: white;
            }
            
            .share-btn {
                padding: 8px 16px;
                background: rgba(54, 209, 220, 0.2);
                color: var(--light);
                border: 2px solid #36d1dc;
                border-radius: 50px;
                text-decoration: none;
                display: flex;
                align-items: center;
                gap: 8px;
                transition: var(--transition);
                font-weight: 500;
                cursor: pointer;
            }
            
            .share-btn:hover {
                background: #36d1dc;
                transform: translateY(-2px);
            }
            
            /* Gallery Header */
            .gallery-header {
                text-align: center;
                padding: 5rem 0 3rem;
            }
            
            .gallery-header h1 {
                font-size: 3rem;
                margin-bottom: 1rem;
                background: linear-gradient(90deg, var(--primary), var(--accent));
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }
            
            .gallery-header p {
                font-size: 1.2rem;
                color: #b0b2d0;
                max-width: 600px;
                margin: 0 auto;
            }
            
            /* Gallery Grid */
            .gallery-grid {
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
                gap: 2rem;
                padding-bottom: 4rem;
            }
            
            .gallery-item {
                background: var(--card);
                border-radius: 15px;
                overflow: hidden;
                box-shadow: var(--shadow);
                transition: var(--transition);
                border: 1px solid rgba(255,255,255,0.1);
                cursor: pointer;
            }
            
            .gallery-item:hover {
                transform: translateY(-10px);
                box-shadow: 0 20px 40px rgba(0,0,0,0.3);
                border-color: var(--primary);
            }
            
            .gallery-img {
                width: 100%;
                height: 250px;
                object-fit: cover;
                display: block;
            }
            
            .gallery-content {
                padding: 1.5rem;
            }
            
            .gallery-content h3 {
                font-size: 1.3rem;
                margin-bottom: 0.5rem;
                color: var(--light);
            }
            
            .gallery-content p {
                color: #b0b2d0;
                font-size: 0.95rem;
                margin-bottom: 1rem;
                line-height: 1.5;
            }
            
            .gallery-tags {
                display: flex;
                flex-wrap: wrap;
                gap: 8px;
            }
            
            .tag {
                background: rgba(124,115,255,0.2);
                color: var(--primary);
                padding: 4px 12px;
                border-radius: 50px;
                font-size: 0.8rem;
            }
            
            /* Lightbox */
            .lightbox {
                display: none;
                position: fixed;
                top: 0;
                left: 0;
                width: 100%;
                height: 100%;
                background: rgba(0,0,0,0.9);
                z-index: 1001;
                align-items: center;
                justify-content: center;
                padding: 20px;
            }
            
            .lightbox.active {
                display: flex;
                animation: fadeIn 0.3s;
            }
            
            @keyframes fadeIn {
                from { opacity: 0; }
                to { opacity: 1; }
            }
            
            .lightbox-content {
                max-width: 90%;
                max-height: 90%;
                position: relative;
            }
            
            .lightbox-img {
                max-width: 100%;
                max-height: 80vh;
                border-radius: 10px;
                box-shadow: 0 20px 50px rgba(0,0,0,0.5);
            }
            
            .lightbox-info {
                position: absolute;
                bottom: -80px;
                left: 0;
                right: 0;
                text-align: center;
                color: white;
            }
            
            .lightbox-info h3 {
                font-size: 1.5rem;
                margin-bottom: 0.5rem;
            }
            
            .lightbox-info p {
                color: #b0b2d0;
                font-size: 1rem;
            }
            
            .lightbox-close {
                position: absolute;
                top: -50px;
                right: 0;
                background: var(--accent);
                color: white;
                width: 40px;
                height: 40px;
                border-radius: 50%;
                display: flex;
                align-items: center;
                justify-content: center;
                font-size: 1.2rem;
                cursor: pointer;
                transition: var(--transition);
            }
            
            .lightbox-close:hover {
                background: #ff5577;
                transform: rotate(90deg);
            }
            
            .lightbox-nav {
                position: absolute;
                top: 50%;
                transform: translateY(-50%);
                background: rgba(124,115,255,0.8);
                color: white;
                width: 50px;
                height: 50px;
                border-radius: 50%;
                display: flex;
                align-items: center;
                justify-content: center;
                font-size: 1.5rem;
                cursor: pointer;
                transition: var(--transition);
                border: none;
            }
            
            .lightbox-nav:hover {
                background: var(--primary);
            }
            
            .lightbox-prev {
                left: 20px;
            }
            
            .lightbox-next {
                right: 20px;
            }
            
            /* Admin Panel */
            .admin-panel {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                padding: 1rem 0;
                color: white;
            }
            
            .admin-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
            }
            
            .admin-btn {
                background: rgba(255,255,255,0.2);
                color: white;
                padding: 8px 16px;
                border-radius: 50px;
                text-decoration: none;
                font-size: 0.9rem;
                border: 1px solid rgba(255,255,255,0.3);
                margin-left: 10px;
                transition: var(--transition);
            }
            
            .admin-btn:hover {
                background: rgba(255,255,255,0.3);
                transform: translateY(-2px);
            }
            
            /* Footer */
            footer {
                text-align: center;
                padding: 2rem 0;
                margin-top: 3rem;
                color: #8a8ca8;
                border-top: 1px solid rgba(255,255,255,0.1);
            }
            
            .footer-credit {
                margin-top: 1rem;
                font-size: 0.9rem;
                color: #7c73ff;
                font-style: italic;
            }
            
            /* Responsive */
            @media (max-width: 768px) {
                .gallery-grid {
                    grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
                    gap: 1rem;
                }
                
                .gallery-header h1 {
                    font-size: 2.2rem;
                }
                
                .lightbox-nav {
                    width: 40px;
                    height: 40px;
                    font-size: 1.2rem;
                }
                
                .lightbox-prev {
                    left: 10px;
                }
                
                .lightbox-next {
                    right: 10px;
                }
                
                .header-content {
                    flex-direction: column;
                }
                
                .nav-links {
                    width: 100%;
                    justify-content: center;
                }
            }
            
            .empty-gallery {
                text-align: center;
                padding: 4rem 2rem;
                color: #b0b2d0;
            }
            
            .empty-gallery i {
                font-size: 4rem;
                margin-bottom: 1rem;
                color: var(--primary);
                opacity: 0.5;
            }
            
            /* Toast Notification */
            .toast {
                position: fixed;
                bottom: 20px;
                right: 20px;
                background: var(--primary);
                color: white;
                padding: 1rem 1.5rem;
                border-radius: 10px;
                box-shadow: var(--shadow);
                z-index: 1000;
                display: flex;
                align-items: center;
                gap: 10px;
                animation: slideIn 0.3s ease;
                transform: translateX(0);
            }
            
            @keyframes slideIn {
                from { transform: translateX(100%); }
                to { transform: translateX(0); }
            }
            
            .toast.hide {
                animation: slideOut 0.3s ease;
                transform: translateX(100%);
            }
            
            @keyframes slideOut {
                from { transform: translateX(0); }
                to { transform: translateX(100%); }
            }
        </style>
    </head>
    <body>
        {% if session.user_id and session.is_admin %}
        <div class="admin-panel">
            <div class="container">
                <div class="admin-header">
                    <div><i class="fas fa-images"></i> Gallery Admin</div>
                    <div>
                        <a href="/admin/manage-gallery" class="admin-btn"><i class="fas fa-edit"></i> Manage Gallery</a>
                        <a href="/admin" class="admin-btn"><i class="fas fa-tachometer-alt"></i> Dashboard</a>
                        <a href="/logout" class="admin-btn"><i class="fas fa-sign-out-alt"></i> Logout</a>
                    </div>
                </div>
            </div>
        </div>
        {% endif %}
        
        <header>
            <div class="container">
                <div class="header-content">
                    <a href="/" class="logo">
                        <div class="logo-icon">
                            <i class="fas fa-user"></i>
                        </div>
                        Kathiravan<span>Portfolio</span>
                    </a>
                    <div class="nav-links">
                        <a href="/role/uxui" class="nav-link">
                            <i class="fas fa-palette"></i> UX/UI
                        </a>
                        <a href="/role/artist" class="nav-link active">
                            <i class="fas fa-paint-brush"></i> Digital Art
                        </a>
                        <a href="/role/marketing" class="nav-link">
                            <i class="fas fa-chart-line"></i> Marketing
                        </a>
                        <a href="/role/aiml" class="nav-link">
                            <i class="fas fa-robot"></i> AI/ML
                        </a>
                        <button class="share-btn" id="share-btn">
                            <i class="fas fa-share-alt"></i> Share Gallery
                        </button>
                    </div>
                </div>
            </div>
        </header>
        
        <section class="gallery-header">
            <div class="container">
                <h1>Digital Art Gallery</h1>
                <p>A collection of digital artwork showcasing various styles and techniques</p>
            </div>
        </section>
        
        <div class="container">
            {% if images %}
            <div class="gallery-grid">
                {% for image in images %}
                <div class="gallery-item" data-index="{{ loop.index0 }}" 
                     data-title="{{ image.title }}" 
                     data-description="{{ image.description }}"
                     data-tags="{{ image.tags }}">
                    <img src="/uploads/gallery/{{ image.filename }}" alt="{{ image.title }}" class="gallery-img">
                    <div class="gallery-content">
                        <h3>{{ image.title }}</h3>
                        <p>{{ image.description[:100] }}{% if image.description|length > 100 %}...{% endif %}</p>
                        {% if image.tags %}
                        <div class="gallery-tags">
                            {% for tag in image.tags.split(',') %}
                            <span class="tag">{{ tag.strip() }}</span>
                            {% endfor %}
                        </div>
                        {% endif %}
                    </div>
                </div>
                {% endfor %}
            </div>
            {% else %}
            <div class="empty-gallery">
                <i class="fas fa-image"></i>
                <h2>No Images in Gallery</h2>
                <p>The gallery is currently empty. Check back soon for updates!</p>
                {% if session.user_id and session.is_admin %}
                <a href="/admin/manage-gallery" class="admin-btn" style="margin-top: 1rem; display: inline-block;">
                    <i class="fas fa-upload"></i> Upload Images
                </a>
                {% endif %}
            </div>
            {% endif %}
        </div>
        
        <footer>
            <div class="container">
                <p>&copy; {{ datetime.utcnow().year }} Kathiravan Portfolio. All rights reserved.</p>
                <div class="footer-credit">Redesigned by Kathir</div>
            </div>
        </footer>
        
        <!-- Lightbox -->
        <div class="lightbox" id="lightbox">
            <button class="lightbox-close" id="lightbox-close">
                <i class="fas fa-times"></i>
            </button>
            
            <button class="lightbox-nav lightbox-prev" id="lightbox-prev">
                <i class="fas fa-chevron-left"></i>
            </button>
            
            <div class="lightbox-content">
                <img id="lightbox-img" class="lightbox-img" src="" alt="">
                <div class="lightbox-info">
                    <h3 id="lightbox-title"></h3>
                    <p id="lightbox-description"></p>
                    <div id="lightbox-tags" class="gallery-tags"></div>
                </div>
            </div>
            
            <button class="lightbox-nav lightbox-next" id="lightbox-next">
                <i class="fas fa-chevron-right"></i>
            </button>
        </div>
        
        <!-- Toast Notification -->
        <div class="toast" id="toast" style="display: none;">
            <i class="fas fa-check-circle"></i>
            <span id="toast-message">Link copied to clipboard!</span>
        </div>
        
        <script>
            document.addEventListener('DOMContentLoaded', function() {
                const galleryItems = document.querySelectorAll('.gallery-item');
                const lightbox = document.getElementById('lightbox');
                const lightboxImg = document.getElementById('lightbox-img');
                const lightboxTitle = document.getElementById('lightbox-title');
                const lightboxDescription = document.getElementById('lightbox-description');
                const lightboxTags = document.getElementById('lightbox-tags');
                const lightboxClose = document.getElementById('lightbox-close');
                const lightboxPrev = document.getElementById('lightbox-prev');
                const lightboxNext = document.getElementById('lightbox-next');
                const shareBtn = document.getElementById('share-btn');
                const toast = document.getElementById('toast');
                const toastMessage = document.getElementById('toast-message');
                
                let currentIndex = 0;
                const images = Array.from(galleryItems);
                
                // Open lightbox
                galleryItems.forEach(item => {
                    item.addEventListener('click', function() {
                        currentIndex = parseInt(this.getAttribute('data-index'));
                        updateLightbox();
                        lightbox.classList.add('active');
                        document.body.style.overflow = 'hidden';
                    });
                });
                
                // Update lightbox content
                function updateLightbox() {
                    if (images.length === 0) return;
                    
                    const currentItem = images[currentIndex];
                    const imgSrc = currentItem.querySelector('.gallery-img').src;
                    const title = currentItem.getAttribute('data-title');
                    const description = currentItem.getAttribute('data-description');
                    const tags = currentItem.getAttribute('data-tags');
                    
                    lightboxImg.src = imgSrc;
                    lightboxTitle.textContent = title;
                    lightboxDescription.textContent = description;
                    
                    // Update tags
                    lightboxTags.innerHTML = '';
                    if (tags) {
                        tags.split(',').forEach(tag => {
                            const tagSpan = document.createElement('span');
                            tagSpan.className = 'tag';
                            tagSpan.textContent = tag.trim();
                            lightboxTags.appendChild(tagSpan);
                        });
                    }
                }
                
                // Close lightbox
                lightboxClose.addEventListener('click', function() {
                    lightbox.classList.remove('active');
                    document.body.style.overflow = 'auto';
                });
                
                // Navigate lightbox
                lightboxPrev.addEventListener('click', function() {
                    currentIndex = (currentIndex - 1 + images.length) % images.length;
                    updateLightbox();
                });
                
                lightboxNext.addEventListener('click', function() {
                    currentIndex = (currentIndex + 1) % images.length;
                    updateLightbox();
                });
                
                // Keyboard navigation
                document.addEventListener('keydown', function(e) {
                    if (!lightbox.classList.contains('active')) return;
                    
                    if (e.key === 'Escape') {
                        lightbox.classList.remove('active');
                        document.body.style.overflow = 'auto';
                    } else if (e.key === 'ArrowLeft') {
                        currentIndex = (currentIndex - 1 + images.length) % images.length;
                        updateLightbox();
                    } else if (e.key === 'ArrowRight') {
                        currentIndex = (currentIndex + 1) % images.length;
                        updateLightbox();
                    }
                });
                
                // Close on background click
                lightbox.addEventListener('click', function(e) {
                    if (e.target === lightbox) {
                        lightbox.classList.remove('active');
                        document.body.style.overflow = 'auto';
                    }
                });
                
                // Share functionality
                shareBtn.addEventListener('click', function() {
                    const currentUrl = window.location.href;
                    
                    // Try using the Web Share API first
                    if (navigator.share) {
                        navigator.share({
                            title: 'Kathiravan Portfolio - Digital Art Gallery',
                            text: 'Check out my digital art gallery',
                            url: currentUrl
                        }).catch(console.error);
                    } else {
                        // Fallback: Copy to clipboard
                        navigator.clipboard.writeText(currentUrl).then(function() {
                            showToast('Gallery link copied to clipboard!');
                        }).catch(function() {
                            // Last resort: Show URL in alert
                            alert('Share this link:\n\n' + currentUrl);
                        });
                    }
                });
                
                function showToast(message) {
                    toastMessage.textContent = message;
                    toast.style.display = 'flex';
                    
                    setTimeout(function() {
                        toast.classList.add('hide');
                        setTimeout(function() {
                            toast.style.display = 'none';
                            toast.classList.remove('hide');
                        }, 300);
                    }, 3000);
                }
            });
        </script>
    </body>
    </html>
    '''
    
    return render_template_string(
        template,
        get_gallery_images=get_gallery_images,
        datetime=datetime
    )

# Resume Download
@app.route('/resume/<role>')
def download_resume(role):
    """Download resume for a specific role"""
    resume = get_resume(role)
    if resume and os.path.exists(os.path.join(app.config['UPLOAD_FOLDER'], 'resumes', resume.filename)):
        return send_file(
            os.path.join(app.config['UPLOAD_FOLDER'], 'resumes', resume.filename),
            as_attachment=True,
            download_name=f"kathiravan_{role}_resume_{datetime.utcnow().strftime('%Y%m%d')}.pdf"
        )
    else:
        flash(f'No resume available for {role}', 'error')
        return redirect(f'/role/{role}')

# Serve uploaded files
@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# Admin Routes
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['is_admin'] = user.is_admin
            flash('Login successful!', 'success')
            return redirect('/admin')
        else:
            flash('Invalid username or password', 'error')
    
    login_template = '''
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Admin Login - Kathiravan Portfolio</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                background: #1a1d2e;
                color: white;
                display: flex;
                justify-content: center;
                align-items: center;
                height: 100vh;
                margin: 0;
            }
            .login-box {
                background: #242738;
                padding: 2rem;
                border-radius: 10px;
                box-shadow: 0 10px 30px rgba(0,0,0,0.3);
                width: 350px;
            }
            .login-box h2 {
                text-align: center;
                margin-bottom: 1.5rem;
                color: #7c73ff;
            }
            .form-group {
                margin-bottom: 1rem;
            }
            .form-group label {
                display: block;
                margin-bottom: 0.5rem;
                color: #b0b2d0;
            }
            .form-group input {
                width: 100%;
                padding: 0.75rem;
                border: 1px solid rgba(255,255,255,0.1);
                background: rgba(255,255,255,0.05);
                border-radius: 5px;
                color: white;
                font-size: 1rem;
            }
            .btn {
                width: 100%;
                padding: 0.75rem;
                background: linear-gradient(135deg, #7c73ff, #ff6b8b);
                color: white;
                border: none;
                border-radius: 5px;
                cursor: pointer;
                font-weight: bold;
                font-size: 1rem;
                margin-top: 1rem;
                transition: all 0.3s;
            }
            .btn:hover {
                transform: translateY(-2px);
                box-shadow: 0 10px 20px rgba(124,115,255,0.3);
            }
            .alert {
                padding: 0.75rem;
                border-radius: 5px;
                margin-bottom: 1rem;
                border-left: 4px solid;
            }
            .alert-success {
                background: rgba(76, 175, 80, 0.2);
                border-left-color: #4caf50;
                color: #4caf50;
            }
            .alert-error {
                background: rgba(244, 67, 54, 0.2);
                border-left-color: #f44336;
                color: #f44336;
            }
            .info {
                margin-top: 1rem;
                padding: 0.75rem;
                background: rgba(255,255,255,0.05);
                border-radius: 5px;
                font-size: 0.9rem;
                color: #b0b2d0;
            }
            .back-link {
                display: block;
                text-align: center;
                margin-top: 1.5rem;
                color: #7c73ff;
                text-decoration: none;
            }
        </style>
    </head>
    <body>
        <div class="login-box">
            <h2>Admin Login</h2>
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% if messages %}
                    {% for category, message in messages %}
                    <div class="alert alert-{{ category }}">
                        {{ message }}
                    </div>
                    {% endfor %}
                {% endif %}
            {% endwith %}
            <form method="POST">
                <div class="form-group">
                    <label>Username</label>
                    <input type="text" name="username" required>
                </div>
                <div class="form-group">
                    <label>Password</label>
                    <input type="password" name="password" required>
                </div>
                <button type="submit" class="btn">Login</button>
            </form>
            <div class="info">
                <p><strong>Default Credentials:</strong></p>
                <p>Username: admin</p>
                <p>Password: admin123</p>
                <p style="color: #ff6b8b; margin-top: 0.5rem; font-size: 0.8rem;">
                    <i class="fas fa-exclamation-circle"></i> Change after first login
                </p>
            </div>
            <a href="/" class="back-link">
                <i class="fas fa-arrow-left"></i> Back to Portfolio
            </a>
        </div>
    </body>
    </html>
    '''
    
    return render_template_string(login_template)

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully', 'success')
    return redirect('/')

@app.route('/admin')
def admin_dashboard():
    if 'user_id' not in session or not session.get('is_admin'):
        return redirect('/login')
    
    # Get stats
    total_images = GalleryImage.query.count()
    total_resumes = Resume.query.count()
    total_links = RoleLink.query.count()
    
    # Get recent uploads
    recent_images = GalleryImage.query.order_by(GalleryImage.uploaded_at.desc()).limit(5).all()
    
    dashboard_template = '''
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Admin Dashboard - Kathiravan Portfolio</title>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
        <style>
            body {
                font-family: 'Poppins', sans-serif;
                background: #1a1d2e;
                color: white;
                margin: 0;
                padding: 20px;
            }
            .container {
                max-width: 1200px;
                margin: 0 auto;
            }
            .header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 2rem;
                padding-bottom: 1rem;
                border-bottom: 1px solid rgba(255,255,255,0.1);
                flex-wrap: wrap;
                gap: 1rem;
            }
            .header h1 {
                color: #7c73ff;
                margin: 0;
                font-size: 2rem;
            }
            .btn {
                padding: 0.75rem 1.5rem;
                background: #7c73ff;
                color: white;
                text-decoration: none;
                border-radius: 10px;
                margin-left: 0.5rem;
                transition: all 0.3s;
                border: none;
                cursor: pointer;
                font-weight: 500;
            }
            .btn:hover {
                background: #6a62e6;
                transform: translateY(-2px);
                box-shadow: 0 10px 20px rgba(124,115,255,0.3);
            }
            .btn-danger {
                background: #ff6b8b;
            }
            .btn-danger:hover {
                background: #ff5577;
            }
            .btn-success {
                background: #36d1dc;
            }
            .btn-success:hover {
                background: #2bc4cf;
            }
            .stats-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                gap: 1.5rem;
                margin-bottom: 2rem;
            }
            .stat-card {
                background: #242738;
                padding: 1.5rem;
                border-radius: 15px;
                box-shadow: 0 5px 15px rgba(0,0,0,0.2);
                border: 1px solid rgba(255,255,255,0.1);
                text-align: center;
            }
            .stat-card h3 {
                font-size: 2.5rem;
                margin: 0;
                color: #7c73ff;
            }
            .stat-card p {
                color: #b0b2d0;
                margin: 0.5rem 0 0 0;
            }
            .dashboard-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
                gap: 1.5rem;
                margin-bottom: 2rem;
            }
            .dashboard-card {
                background: #242738;
                padding: 1.5rem;
                border-radius: 15px;
                box-shadow: 0 5px 15px rgba(0,0,0,0.2);
                border: 1px solid rgba(255,255,255,0.1);
            }
            .dashboard-card h3 {
                color: #7c73ff;
                margin-top: 0;
                display: flex;
                align-items: center;
                gap: 10px;
            }
            .dashboard-card ul {
                list-style: none;
                padding: 0;
                margin: 1rem 0 0 0;
            }
            .dashboard-card li {
                padding: 0.75rem;
                background: rgba(255,255,255,0.05);
                border-radius: 8px;
                margin-bottom: 0.5rem;
                display: flex;
                align-items: center;
                gap: 10px;
            }
            .dashboard-card li i {
                color: #7c73ff;
            }
            .action-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 1rem;
                margin-top: 1rem;
            }
            .action-btn {
                display: block;
                padding: 1rem;
                background: rgba(124,115,255,0.2);
                color: white;
                text-decoration: none;
                border-radius: 10px;
                text-align: center;
                border: 1px solid rgba(124,115,255,0.3);
                transition: all 0.3s;
            }
            .action-btn:hover {
                background: rgba(124,115,255,0.3);
                transform: translateY(-3px);
                border-color: #7c73ff;
            }
            .alert {
                padding: 1rem;
                border-radius: 10px;
                margin-bottom: 1.5rem;
                background: rgba(255,255,255,0.05);
                border: 1px solid rgba(255,255,255,0.1);
                border-left: 4px solid #7c73ff;
            }
            .alert-success {
                border-left-color: #4CAF50;
                color: #4CAF50;
            }
            @media (max-width: 768px) {
                .header {
                    flex-direction: column;
                    align-items: flex-start;
                }
                .header-buttons {
                    display: flex;
                    gap: 0.5rem;
                    flex-wrap: wrap;
                }
                .btn {
                    margin: 0;
                }
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1><i class="fas fa-tachometer-alt"></i> Admin Dashboard</h1>
                <div class="header-buttons">
                    <a href="/" class="btn"><i class="fas fa-eye"></i> View Site</a>
                    <a href="/logout" class="btn btn-danger"><i class="fas fa-sign-out-alt"></i> Logout</a>
                </div>
            </div>
            
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% if messages %}
                    {% for category, message in messages %}
                    <div class="alert alert-{{ category }}">
                        {{ message }}
                    </div>
                    {% endfor %}
                {% endif %}
            {% endwith %}
            
            <div class="stats-grid">
                <div class="stat-card">
                    <h3>{{ total_images }}</h3>
                    <p>Gallery Images</p>
                </div>
                <div class="stat-card">
                    <h3>{{ total_resumes }}</h3>
                    <p>Uploaded Resumes</p>
                </div>
                <div class="stat-card">
                    <h3>{{ total_links }}</h3>
                    <p>Role Links</p>
                </div>
                <div class="stat-card">
                    <h3>4</h3>
                    <p>Portfolio Roles</p>
                </div>
            </div>
            
            <div class="dashboard-grid">
                <div class="dashboard-card">
                    <h3><i class="fas fa-cogs"></i> Quick Actions</h3>
                    <div class="action-grid">
                        <a href="/admin/upload-resume" class="action-btn">
                            <i class="fas fa-file-upload"></i> Upload Resume
                        </a>
                        <a href="/admin/manage-gallery" class="action-btn">
                            <i class="fas fa-images"></i> Manage Gallery
                        </a>
                        <a href="/admin/manage-links" class="action-btn">
                            <i class="fas fa-link"></i> Manage Links
                        </a>
                        <a href="/admin/edit/general" class="action-btn">
                            <i class="fas fa-edit"></i> Edit Content
                        </a>
                    </div>
                </div>
                
                <div class="dashboard-card">
                    <h3><i class="fas fa-images"></i> Recent Gallery Uploads</h3>
                    {% if recent_images %}
                    <ul>
                        {% for image in recent_images %}
                        <li>
                            <i class="fas fa-image"></i>
                            <div>
                                <strong>{{ image.title }}</strong><br>
                                <small>{{ image.uploaded_at.strftime('%Y-%m-%d') }}</small>
                            </div>
                        </li>
                        {% endfor %}
                    </ul>
                    {% else %}
                    <p style="color: #b0b2d0; text-align: center; padding: 1rem;">
                        No gallery images uploaded yet.
                    </p>
                    {% endif %}
                </div>
                
                <div class="dashboard-card">
                    <h3><i class="fas fa-user-cog"></i> Role Management</h3>
                    <div class="action-grid">
                        <a href="/role/uxui" class="action-btn" target="_blank">UX/UI Portfolio</a>
                        <a href="/role/artist" class="action-btn" target="_blank">Digital Art</a>
                        <a href="/role/marketing" class="action-btn" target="_blank">Marketing</a>
                        <a href="/role/aiml" class="action-btn" target="_blank">AI/ML</a>
                    </div>
                </div>
            </div>
            
            <div class="dashboard-card">
                <h3><i class="fas fa-info-circle"></i> System Information</h3>
                <p style="color: #b0b2d0;">
                    <strong>Portfolio Name:</strong> Kathiravan Portfolio<br>
                    <strong>Redesigned by:</strong> Kathir<br>
                    <strong>Upload Directory:</strong> {{ app.config['UPLOAD_FOLDER'] }}<br>
                    <strong>Max File Size:</strong> 16MB<br>
                    <strong>Allowed Formats:</strong> PDF, PNG, JPG, JPEG, GIF, WEBP<br>
                    <strong>Roles Supported:</strong> UX/UI, Digital Art, Marketing, AI/ML<br>
                    <strong>Share URLs:</strong> /role/uxui, /role/artist, /role/marketing, /role/aiml
                </p>
            </div>
        </div>
    </body>
    </html>
    '''
    
    return render_template_string(
        dashboard_template,
        total_images=total_images,
        total_resumes=total_resumes,
        total_links=total_links,
        recent_images=recent_images,
        app=app
    )

# Resume Upload (keep the same as before)
@app.route('/admin/upload-resume', methods=['GET', 'POST'])
def upload_resume():
    if 'user_id' not in session or not session.get('is_admin'):
        return redirect('/login')
    
    if request.method == 'POST':
        role = request.form['role']
        file = request.files['resume']
        
        if not file or file.filename == '':
            flash('No file selected', 'error')
            return redirect(request.url)
        
        if not allowed_file(file.filename):
            flash('Only PDF files are allowed', 'error')
            return redirect(request.url)
        
        if file and allowed_file(file.filename):
            filename = secure_filename(f"{role}_resume_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.pdf")
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], 'resumes', filename)
            file.save(file_path)
            
            # Get file size
            file_size = os.path.getsize(file_path)
            
            # Check if resume exists for this role
            existing_resume = Resume.query.filter_by(role=role).first()
            if existing_resume:
                # Delete old file
                old_file_path = os.path.join(app.config['UPLOAD_FOLDER'], 'resumes', existing_resume.filename)
                if os.path.exists(old_file_path):
                    os.remove(old_file_path)
                
                # Update record
                existing_resume.filename = filename
                existing_resume.original_name = file.filename
                existing_resume.file_size = file_size
                existing_resume.updated_at = datetime.utcnow()
            else:
                # Create new record
                resume = Resume(
                    role=role,
                    filename=filename,
                    original_name=file.filename,
                    file_size=file_size
                )
                db.session.add(resume)
            
            db.session.commit()
            flash(f'Resume uploaded successfully for {role}', 'success')
            return redirect('/admin')
    
    upload_template = '''
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Upload Resume - Kathiravan Portfolio</title>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
        <style>
            body {
                font-family: 'Poppins', sans-serif;
                background: #1a1d2e;
                color: white;
                margin: 0;
                padding: 20px;
                min-height: 100vh;
            }
            .container {
                max-width: 800px;
                margin: 0 auto;
            }
            .header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 2rem;
                padding-bottom: 1rem;
                border-bottom: 1px solid rgba(255,255,255,0.1);
                flex-wrap: wrap;
                gap: 1rem;
            }
            .header h1 {
                color: #7c73ff;
                margin: 0;
                display: flex;
                align-items: center;
                gap: 10px;
            }
            .btn {
                padding: 0.75rem 1.5rem;
                background: #7c73ff;
                color: white;
                text-decoration: none;
                border-radius: 10px;
                transition: all 0.3s;
                border: none;
                cursor: pointer;
                font-weight: 500;
            }
            .btn:hover {
                background: #6a62e6;
                transform: translateY(-2px);
                box-shadow: 0 10px 20px rgba(124,115,255,0.3);
            }
            .btn-back {
                background: #36d1dc;
            }
            .btn-back:hover {
                background: #2bc4cf;
            }
            .upload-card {
                background: #242738;
                padding: 2rem;
                border-radius: 15px;
                box-shadow: 0 5px 15px rgba(0,0,0,0.2);
                border: 1px solid rgba(255,255,255,0.1);
            }
            .form-group {
                margin-bottom: 1.5rem;
            }
            .form-group label {
                display: block;
                margin-bottom: 0.5rem;
                color: #b0b2d0;
                font-weight: 500;
            }
            .form-group select,
            .form-group input[type="file"] {
                width: 100%;
                padding: 0.75rem;
                border: 1px solid rgba(255,255,255,0.1);
                background: rgba(255,255,255,0.05);
                border-radius: 8px;
                color: white;
                font-size: 1rem;
            }
            .form-group select:focus,
            .form-group input[type="file"]:focus {
                outline: none;
                border-color: #7c73ff;
                box-shadow: 0 0 0 3px rgba(124,115,255,0.1);
            }
            .file-info {
                padding: 0.75rem;
                background: rgba(255,255,255,0.05);
                border-radius: 8px;
                margin-top: 0.5rem;
                font-size: 0.9rem;
                color: #b0b2d0;
            }
            .alert {
                padding: 1rem;
                border-radius: 10px;
                margin-bottom: 1.5rem;
                background: rgba(255,255,255,0.05);
                border: 1px solid rgba(255,255,255,0.1);
                border-left: 4px solid;
            }
            .alert-success {
                border-left-color: #4CAF50;
                color: #4CAF50;
            }
            .alert-error {
                border-left-color: #ff6b8b;
                color: #ff6b8b;
            }
            .resumes-list {
                margin-top: 2rem;
            }
            .resume-item {
                background: rgba(255,255,255,0.05);
                padding: 1rem;
                border-radius: 10px;
                margin-bottom: 1rem;
                display: flex;
                justify-content: space-between;
                align-items: center;
                flex-wrap: wrap;
                gap: 1rem;
            }
            .resume-info h4 {
                margin: 0;
                color: white;
            }
            .resume-info p {
                margin: 0.25rem 0;
                color: #b0b2d0;
                font-size: 0.9rem;
            }
            .resume-actions {
                display: flex;
                gap: 0.5rem;
            }
            .btn-small {
                padding: 0.5rem 1rem;
                font-size: 0.9rem;
            }
            .btn-download {
                background: #36d1dc;
            }
            .btn-download:hover {
                background: #2bc4cf;
            }
            .btn-delete {
                background: #ff6b8b;
            }
            .btn-delete:hover {
                background: #ff5577;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1><i class="fas fa-file-upload"></i> Upload Resume</h1>
                <div>
                    <a href="/admin" class="btn btn-back"><i class="fas fa-arrow-left"></i> Back to Dashboard</a>
                </div>
            </div>
            
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% if messages %}
                    {% for category, message in messages %}
                    <div class="alert alert-{{ category }}">
                        {{ message }}
                    </div>
                    {% endfor %}
                {% endif %}
            {% endwith %}
            
            <div class="upload-card">
                <form method="POST" enctype="multipart/form-data">
                    <div class="form-group">
                        <label for="role">Select Role</label>
                        <select id="role" name="role" required>
                            <option value="">-- Select a role --</option>
                            <option value="uxui">UX/UI Designer</option>
                            <option value="artist">Digital Artist</option>
                            <option value="marketing">Digital Marketing</option>
                            <option value="aiml">AI/ML Specialist</option>
                        </select>
                    </div>
                    
                    <div class="form-group">
                        <label for="resume">Resume File (PDF only)</label>
                        <input type="file" id="resume" name="resume" accept=".pdf" required>
                        <div class="file-info">
                            <i class="fas fa-info-circle"></i> Maximum file size: 16MB. Only PDF files are accepted.
                        </div>
                    </div>
                    
                    <button type="submit" class="btn">
                        <i class="fas fa-upload"></i> Upload Resume
                    </button>
                </form>
            </div>
            
            <div class="resumes-list">
                <h3 style="color: #7c73ff; margin-bottom: 1rem;">
                    <i class="fas fa-file-pdf"></i> Current Resumes
                </h3>
                
                {% set resumes = Resume.query.all() %}
                {% if resumes %}
                    {% for resume in resumes %}
                    <div class="resume-item">
                        <div class="resume-info">
                            <h4>{{ resume.role|upper }} Resume</h4>
                            <p><i class="fas fa-file"></i> {{ resume.original_name }}</p>
                            <p><i class="fas fa-hdd"></i> {{ format_file_size(resume.file_size) }}</p>
                            <p><i class="fas fa-calendar"></i> Updated: {{ resume.updated_at.strftime('%Y-%m-%d %H:%M') }}</p>
                        </div>
                        <div class="resume-actions">
                            <a href="/resume/{{ resume.role }}" class="btn btn-small btn-download" target="_blank">
                                <i class="fas fa-download"></i> Download
                            </a>
                            <a href="/admin/delete-resume/{{ resume.id }}" 
                               class="btn btn-small btn-delete"
                               onclick="return confirm('Are you sure you want to delete this resume?')">
                                <i class="fas fa-trash"></i> Delete
                            </a>
                        </div>
                    </div>
                    {% endfor %}
                {% else %}
                    <div class="resume-item" style="text-align: center; color: #b0b2d0;">
                        <p><i class="fas fa-file-excel"></i> No resumes uploaded yet.</p>
                    </div>
                {% endif %}
            </div>
        </div>
        
        <script>
            // Update file info when file is selected
            document.getElementById('resume').addEventListener('change', function(e) {
                const file = e.target.files[0];
                if (file) {
                    const fileInfo = document.querySelector('.file-info');
                    fileInfo.innerHTML = `
                        <i class="fas fa-file"></i> Selected: ${file.name}<br>
                        <i class="fas fa-hdd"></i> Size: ${(file.size / 1024 / 1024).toFixed(2)} MB
                    `;
                }
            });
        </script>
    </body>
    </html>
    '''
    
    resumes = Resume.query.all()
    return render_template_string(
        upload_template,
        resumes=resumes,
        format_file_size=format_file_size
    )

# Delete Resume
@app.route('/admin/delete-resume/<int:id>')
def delete_resume(id):
    if 'user_id' not in session or not session.get('is_admin'):
        return redirect('/login')
    
    resume = Resume.query.get_or_404(id)
    
    # Delete file
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], 'resumes', resume.filename)
    if os.path.exists(file_path):
        os.remove(file_path)
    
    # Delete from database
    db.session.delete(resume)
    db.session.commit()
    
    flash('Resume deleted successfully', 'success')
    return redirect('/admin/upload-resume')

# Manage Gallery (keep the same as before)
@app.route('/admin/manage-gallery', methods=['GET', 'POST'])
def manage_gallery():
    if 'user_id' not in session or not session.get('is_admin'):
        return redirect('/login')
    
    if request.method == 'POST':
        # Handle multiple file upload
        files = request.files.getlist('images[]')
        titles = request.form.getlist('titles[]')
        descriptions = request.form.getlist('descriptions[]')
        categories = request.form.getlist('categories[]')
        tags = request.form.getlist('tags[]')
        
        uploaded_count = 0
        
        for i, file in enumerate(files):
            if file and file.filename != '' and allowed_file(file.filename):
                filename = secure_filename(f"gallery_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{i}.{file.filename.rsplit('.', 1)[1].lower()}")
                file_path = os.path.join(app.config['UPLOAD_FOLDER'], 'gallery', filename)
                file.save(file_path)
                
                image = GalleryImage(
                    title=titles[i] if i < len(titles) else file.filename,
                    description=descriptions[i] if i < len(descriptions) else '',
                    filename=filename,
                    category=categories[i] if i < len(categories) else 'uncategorized',
                    tags=tags[i] if i < len(tags) else ''
                )
                db.session.add(image)
                uploaded_count += 1
        
        if uploaded_count > 0:
            db.session.commit()
            flash(f'{uploaded_count} image(s) uploaded successfully', 'success')
        else:
            flash('No valid images were uploaded', 'error')
        
        return redirect('/admin/manage-gallery')
    
    # Get all gallery images
    images = GalleryImage.query.order_by(GalleryImage.order_index, GalleryImage.uploaded_at.desc()).all()
    
    manage_template = '''
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Manage Gallery - Kathiravan Portfolio</title>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
        <style>
            body {
                font-family: 'Poppins', sans-serif;
                background: #1a1d2e;
                color: white;
                margin: 0;
                padding: 20px;
                min-height: 100vh;
            }
            .container {
                max-width: 1400px;
                margin: 0 auto;
            }
            .header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 2rem;
                padding-bottom: 1rem;
                border-bottom: 1px solid rgba(255,255,255,0.1);
                flex-wrap: wrap;
                gap: 1rem;
            }
            .header h1 {
                color: #7c73ff;
                margin: 0;
                display: flex;
                align-items: center;
                gap: 10px;
            }
            .btn {
                padding: 0.75rem 1.5rem;
                background: #7c73ff;
                color: white;
                text-decoration: none;
                border-radius: 10px;
                transition: all 0.3s;
                border: none;
                cursor: pointer;
                font-weight: 500;
            }
            .btn:hover {
                background: #6a62e6;
                transform: translateY(-2px);
                box-shadow: 0 10px 20px rgba(124,115,255,0.3);
            }
            .btn-back {
                background: #36d1dc;
            }
            .btn-back:hover {
                background: #2bc4cf;
            }
            .btn-success {
                background: #4CAF50;
            }
            .btn-success:hover {
                background: #45a049;
            }
            .btn-danger {
                background: #ff6b8b;
            }
            .btn-danger:hover {
                background: #ff5577;
            }
            .upload-card {
                background: #242738;
                padding: 2rem;
                border-radius: 15px;
                box-shadow: 0 5px 15px rgba(0,0,0,0.2);
                border: 1px solid rgba(255,255,255,0.1);
                margin-bottom: 2rem;
            }
            .form-group {
                margin-bottom: 1.5rem;
            }
            .form-group label {
                display: block;
                margin-bottom: 0.5rem;
                color: #b0b2d0;
                font-weight: 500;
            }
            .form-group input[type="text"],
            .form-group input[type="file"],
            .form-group textarea,
            .form-group select {
                width: 100%;
                padding: 0.75rem;
                border: 1px solid rgba(255,255,255,0.1);
                background: rgba(255,255,255,0.05);
                border-radius: 8px;
                color: white;
                font-size: 1rem;
            }
            .form-group textarea {
                min-height: 80px;
                resize: vertical;
            }
            .form-group input:focus,
            .form-group textarea:focus,
            .form-group select:focus {
                outline: none;
                border-color: #7c73ff;
                box-shadow: 0 0 0 3px rgba(124,115,255,0.1);
            }
            .file-input-group {
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 1rem;
                margin-bottom: 1rem;
            }
            .image-preview {
                width: 100%;
                height: 200px;
                background: rgba(255,255,255,0.05);
                border-radius: 8px;
                overflow: hidden;
                display: flex;
                align-items: center;
                justify-content: center;
                margin-top: 0.5rem;
            }
            .image-preview img {
                max-width: 100%;
                max-height: 100%;
                object-fit: contain;
            }
            .add-more-btn {
                margin-top: 1rem;
                background: rgba(124,115,255,0.2);
                border: 2px dashed #7c73ff;
                color: #7c73ff;
                padding: 1rem;
                border-radius: 8px;
                cursor: pointer;
                text-align: center;
                transition: all 0.3s;
            }
            .add-more-btn:hover {
                background: rgba(124,115,255,0.3);
            }
            .gallery-grid {
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
                gap: 1.5rem;
                margin-top: 2rem;
            }
            .gallery-item {
                background: rgba(255,255,255,0.05);
                border-radius: 10px;
                overflow: hidden;
                border: 1px solid rgba(255,255,255,0.1);
            }
            .gallery-img {
                width: 100%;
                height: 180px;
                object-fit: cover;
            }
            .gallery-info {
                padding: 1rem;
            }
            .gallery-info h4 {
                margin: 0 0 0.5rem 0;
                color: white;
            }
            .gallery-info p {
                margin: 0.25rem 0;
                color: #b0b2d0;
                font-size: 0.9rem;
            }
            .gallery-actions {
                padding: 0.75rem;
                background: rgba(0,0,0,0.3);
                display: flex;
                gap: 0.5rem;
            }
            .btn-small {
                padding: 0.5rem 1rem;
                font-size: 0.9rem;
                flex: 1;
                text-align: center;
            }
            .alert {
                padding: 1rem;
                border-radius: 10px;
                margin-bottom: 1.5rem;
                background: rgba(255,255,255,0.05);
                border: 1px solid rgba(255,255,255,0.1);
                border-left: 4px solid;
            }
            .alert-success {
                border-left-color: #4CAF50;
                color: #4CAF50;
            }
            .alert-error {
                border-left-color: #ff6b8b;
                color: #ff6b8b;
            }
            @media (max-width: 768px) {
                .file-input-group {
                    grid-template-columns: 1fr;
                }
                .gallery-grid {
                    grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
                }
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1><i class="fas fa-images"></i> Manage Gallery</h1>
                <div>
                    <a href="/gallery" class="btn btn-back" target="_blank">
                        <i class="fas fa-eye"></i> View Gallery
                    </a>
                    <a href="/admin" class="btn">
                        <i class="fas fa-arrow-left"></i> Back to Dashboard
                    </a>
                </div>
            </div>
            
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% if messages %}
                    {% for category, message in messages %}
                    <div class="alert alert-{{ category }}">
                        {{ message }}
                    </div>
                    {% endfor %}
                {% endif %}
            {% endwith %}
            
            <div class="upload-card">
                <h3 style="color: #7c73ff; margin-top: 0; margin-bottom: 1.5rem;">
                    <i class="fas fa-upload"></i> Upload Images
                </h3>
                
                <form method="POST" enctype="multipart/form-data" id="upload-form">
                    <div id="file-inputs">
                        <!-- Dynamic file inputs will be added here -->
                        <div class="file-input-group" data-index="0">
                            <div>
                                <div class="form-group">
                                    <label>Image File</label>
                                    <input type="file" name="images[]" accept="image/*" required 
                                           onchange="previewImage(this, 0)">
                                    <div class="image-preview" id="preview-0"></div>
                                </div>
                            </div>
                            <div>
                                <div class="form-group">
                                    <label>Title</label>
                                    <input type="text" name="titles[]" placeholder="Image title" required>
                                </div>
                                <div class="form-group">
                                    <label>Description</label>
                                    <textarea name="descriptions[]" placeholder="Image description"></textarea>
                                </div>
                                <div class="form-group">
                                    <label>Category</label>
                                    <input type="text" name="categories[]" placeholder="e.g., Character, Landscape, Concept">
                                </div>
                                <div class="form-group">
                                    <label>Tags (comma-separated)</label>
                                    <input type="text" name="tags[]" placeholder="digital, art, painting, etc.">
                                </div>
                            </div>
                        </div>
                    </div>
                    
                    <div class="add-more-btn" onclick="addMoreFiles()">
                        <i class="fas fa-plus"></i> Add More Images
                    </div>
                    
                    <button type="submit" class="btn btn-success" style="margin-top: 1.5rem;">
                        <i class="fas fa-upload"></i> Upload All Images
                    </button>
                </form>
            </div>
            
            <div>
                <h3 style="color: #7c73ff; margin-bottom: 1.5rem;">
                    <i class="fas fa-th-list"></i> Gallery Images ({{ images|length }})
                </h3>
                
                {% if images %}
                <div class="gallery-grid">
                    {% for image in images %}
                    <div class="gallery-item">
                        <img src="/uploads/gallery/{{ image.filename }}" alt="{{ image.title }}" class="gallery-img">
                        <div class="gallery-info">
                            <h4>{{ image.title }}</h4>
                            <p><i class="fas fa-tag"></i> {{ image.category|default('Uncategorized') }}</p>
                            <p><i class="fas fa-calendar"></i> {{ image.uploaded_at.strftime('%Y-%m-%d') }}</p>
                            {% if image.tags %}
                            <p><i class="fas fa-hashtag"></i> {{ image.tags|truncate(30) }}</p>
                            {% endif %}
                        </div>
                        <div class="gallery-actions">
                            <a href="/admin/delete-image/{{ image.id }}" 
                               class="btn btn-small btn-danger"
                               onclick="return confirm('Are you sure you want to delete this image?')">
                                <i class="fas fa-trash"></i> Delete
                            </a>
                        </div>
                    </div>
                    {% endfor %}
                </div>
                {% else %}
                <div style="text-align: center; padding: 3rem; color: #b0b2d0;">
                    <i class="fas fa-image" style="font-size: 3rem; opacity: 0.5; margin-bottom: 1rem;"></i>
                    <h3>No Images Yet</h3>
                    <p>Upload some images to get started!</p>
                </div>
                {% endif %}
            </div>
        </div>
        
        <script>
            let fileIndex = 1;
            
            function addMoreFiles() {
                const fileInputs = document.getElementById('file-inputs');
                const newInput = document.createElement('div');
                newInput.className = 'file-input-group';
                newInput.setAttribute('data-index', fileIndex);
                
                newInput.innerHTML = `
                    <div>
                        <div class="form-group">
                            <label>Image File</label>
                            <input type="file" name="images[]" accept="image/*" required 
                                   onchange="previewImage(this, ${fileIndex})">
                            <div class="image-preview" id="preview-${fileIndex}"></div>
                        </div>
                    </div>
                    <div>
                        <div class="form-group">
                            <label>Title</label>
                            <input type="text" name="titles[]" placeholder="Image title" required>
                        </div>
                        <div class="form-group">
                            <label>Description</label>
                            <textarea name="descriptions[]" placeholder="Image description"></textarea>
                        </div>
                        <div class="form-group">
                            <label>Category</label>
                            <input type="text" name="categories[]" placeholder="e.g., Character, Landscape, Concept">
                        </div>
                        <div class="form-group">
                            <label>Tags (comma-separated)</label>
                            <input type="text" name="tags[]" placeholder="digital, art, painting, etc.">
                        </div>
                    </div>
                `;
                
                fileInputs.appendChild(newInput);
                fileIndex++;
            }
            
            function previewImage(input, index) {
                const preview = document.getElementById(`preview-${index}`);
                if (input.files && input.files[0]) {
                    const reader = new FileReader();
                    reader.onload = function(e) {
                        preview.innerHTML = `<img src="${e.target.result}" alt="Preview">`;
                    }
                    reader.readAsDataURL(input.files[0]);
                } else {
                    preview.innerHTML = '<i class="fas fa-image" style="font-size: 3rem; opacity: 0.3;"></i>';
                }
            }
            
            // Initialize previews
            document.addEventListener('DOMContentLoaded', function() {
                const previews = document.querySelectorAll('.image-preview');
                previews.forEach(preview => {
                    preview.innerHTML = '<i class="fas fa-image" style="font-size: 3rem; opacity: 0.3;"></i>';
                });
            });
        </script>
    </body>
    </html>
    '''
    
    return render_template_string(manage_template, images=images)

# Delete Gallery Image
@app.route('/admin/delete-image/<int:id>')
def delete_image(id):
    if 'user_id' not in session or not session.get('is_admin'):
        return redirect('/login')
    
    image = GalleryImage.query.get_or_404(id)
    
    # Delete file
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], 'gallery', image.filename)
    if os.path.exists(file_path):
        os.remove(file_path)
    
    # Delete from database
    db.session.delete(image)
    db.session.commit()
    
    flash('Image deleted successfully', 'success')
    return redirect('/admin/manage-gallery')

# Manage Links (keep the same as before)
@app.route('/admin/manage-links', methods=['GET', 'POST'])
def manage_links():
    if 'user_id' not in session or not session.get('is_admin'):
        return redirect('/login')
    
    if request.method == 'POST':
        if 'delete' in request.form:
            # Delete link
            link_id = request.form.get('delete')
            link = RoleLink.query.get(link_id)
            if link:
                db.session.delete(link)
                db.session.commit()
                flash('Link deleted successfully', 'success')
        else:
            # Add new link
            role = request.form['role']
            title = request.form['title']
            url = request.form['url']
            icon = request.form['icon']
            
            link = RoleLink(
                role=role,
                title=title,
                url=url,
                icon=icon or 'fas fa-link'
            )
            db.session.add(link)
            db.session.commit()
            flash('Link added successfully', 'success')
        
        return redirect('/admin/manage-links')
    
    # Get all links grouped by role
    links = RoleLink.query.order_by(RoleLink.role, RoleLink.order_index).all()
    
    manage_template = '''
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Manage Links - Kathiravan Portfolio</title>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
        <style>
            body {
                font-family: 'Poppins', sans-serif;
                background: #1a1d2e;
                color: white;
                margin: 0;
                padding: 20px;
                min-height: 100vh;
            }
            .container {
                max-width: 1200px;
                margin: 0 auto;
            }
            .header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 2rem;
                padding-bottom: 1rem;
                border-bottom: 1px solid rgba(255,255,255,0.1);
                flex-wrap: wrap;
                gap: 1rem;
            }
            .header h1 {
                color: #7c73ff;
                margin: 0;
                display: flex;
                align-items: center;
                gap: 10px;
            }
            .btn {
                padding: 0.75rem 1.5rem;
                background: #7c73ff;
                color: white;
                text-decoration: none;
                border-radius: 10px;
                transition: all 0.3s;
                border: none;
                cursor: pointer;
                font-weight: 500;
            }
            .btn:hover {
                background: #6a62e6;
                transform: translateY(-2px);
                box-shadow: 0 10px 20px rgba(124,115,255,0.3);
            }
            .btn-back {
                background: #36d1dc;
            }
            .btn-back:hover {
                background: #2bc4cf;
            }
            .btn-success {
                background: #4CAF50;
            }
            .btn-success:hover {
                background: #45a049;
            }
            .btn-danger {
                background: #ff6b8b;
            }
            .btn-danger:hover {
                background: #ff5577;
            }
            .add-link-card {
                background: #242738;
                padding: 2rem;
                border-radius: 15px;
                box-shadow: 0 5px 15px rgba(0,0,0,0.2);
                border: 1px solid rgba(255,255,255,0.1);
                margin-bottom: 2rem;
            }
            .form-group {
                margin-bottom: 1.5rem;
            }
            .form-group label {
                display: block;
                margin-bottom: 0.5rem;
                color: #b0b2d0;
                font-weight: 500;
            }
            .form-group input[type="text"],
            .form-group select {
                width: 100%;
                padding: 0.75rem;
                border: 1px solid rgba(255,255,255,0.1);
                background: rgba(255,255,255,0.05);
                border-radius: 8px;
                color: white;
                font-size: 1rem;
            }
            .form-group input:focus,
            .form-group select:focus {
                outline: none;
                border-color: #7c73ff;
                box-shadow: 0 0 0 3px rgba(124,115,255,0.1);
            }
            .form-row {
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 1rem;
            }
            .links-grid {
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
                gap: 1.5rem;
                margin-top: 2rem;
            }
            .link-card {
                background: rgba(255,255,255,0.05);
                padding: 1.5rem;
                border-radius: 10px;
                border: 1px solid rgba(255,255,255,0.1);
            }
            .link-header {
                display: flex;
                align-items: center;
                gap: 10px;
                margin-bottom: 1rem;
            }
            .link-icon {
                width: 40px;
                height: 40px;
                background: rgba(124,115,255,0.2);
                border-radius: 8px;
                display: flex;
                align-items: center;
                justify-content: center;
                font-size: 1.2rem;
                color: #7c73ff;
            }
            .link-info h4 {
                margin: 0;
                color: white;
            }
            .link-info span {
                color: #b0b2d0;
                font-size: 0.9rem;
            }
            .link-url {
                margin: 1rem 0;
                padding: 0.75rem;
                background: rgba(0,0,0,0.2);
                border-radius: 5px;
                word-break: break-all;
                font-size: 0.9rem;
                color: #b0b2d0;
            }
            .link-actions {
                display: flex;
                gap: 0.5rem;
            }
            .btn-small {
                padding: 0.5rem 1rem;
                font-size: 0.9rem;
                flex: 1;
                text-align: center;
            }
            .alert {
                padding: 1rem;
                border-radius: 10px;
                margin-bottom: 1.5rem;
                background: rgba(255,255,255,0.05);
                border: 1px solid rgba(255,255,255,0.1);
                border-left: 4px solid;
            }
            .alert-success {
                border-left-color: #4CAF50;
                color: #4CAF50;
            }
            .alert-error {
                border-left-color: #ff6b8b;
                color: #ff6b8b;
            }
            .role-section {
                margin-bottom: 2rem;
            }
            .role-section h3 {
                color: #7c73ff;
                margin-bottom: 1rem;
                padding-bottom: 0.5rem;
                border-bottom: 1px solid rgba(255,255,255,0.1);
            }
            @media (max-width: 768px) {
                .form-row {
                    grid-template-columns: 1fr;
                }
                .links-grid {
                    grid-template-columns: 1fr;
                }
            }
            .icon-preview {
                display: flex;
                align-items: center;
                gap: 10px;
                margin-top: 0.5rem;
            }
            .icon-preview i {
                font-size: 1.5rem;
                color: #7c73ff;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1><i class="fas fa-link"></i> Manage Links</h1>
                <div>
                    <a href="/admin" class="btn btn-back"><i class="fas fa-arrow-left"></i> Back to Dashboard</a>
                </div>
            </div>
            
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% if messages %}
                    {% for category, message in messages %}
                    <div class="alert alert-{{ category }}">
                        {{ message }}
                    </div>
                    {% endfor %}
                {% endif %}
            {% endwith %}
            
            <div class="add-link-card">
                <h3 style="color: #7c73ff; margin-top: 0; margin-bottom: 1.5rem;">
                    <i class="fas fa-plus-circle"></i> Add New Link
                </h3>
                
                <form method="POST">
                    <div class="form-row">
                        <div class="form-group">
                            <label for="role">Role</label>
                            <select id="role" name="role" required>
                                <option value="">-- Select a role --</option>
                                <option value="uxui">UX/UI Designer</option>
                                <option value="artist">Digital Artist</option>
                                <option value="marketing">Digital Marketing</option>
                                <option value="aiml">AI/ML Specialist</option>
                            </select>
                        </div>
                        
                        <div class="form-group">
                            <label for="icon">Icon (Font Awesome class)</label>
                            <input type="text" id="icon" name="icon" placeholder="fas fa-link" 
                                   oninput="updateIconPreview(this.value)">
                            <div class="icon-preview">
                                <i id="icon-preview" class="fas fa-link"></i>
                                <span id="icon-text">fas fa-link</span>
                            </div>
                        </div>
                    </div>
                    
                    <div class="form-group">
                        <label for="title">Link Title</label>
                        <input type="text" id="title" name="title" placeholder="e.g., Dribbble Profile" required>
                    </div>
                    
                    <div class="form-group">
                        <label for="url">URL</label>
                        <input type="text" id="url" name="url" placeholder="https://example.com" required>
                    </div>
                    
                    <button type="submit" class="btn btn-success">
                        <i class="fas fa-plus"></i> Add Link
                    </button>
                </form>
            </div>
            
            <div>
                <h3 style="color: #7c73ff; margin-bottom: 1.5rem;">
                    <i class="fas fa-th-list"></i> Current Links ({{ links|length }})
                </h3>
                
                {% if links %}
                    {% set roles = ['uxui', 'artist', 'marketing', 'aiml'] %}
                    {% for role in roles %}
                        {% set role_links = links|selectattr('role', 'equalto', role)|list %}
                        {% if role_links %}
                        <div class="role-section">
                            <h3>{{ role|upper }} Links ({{ role_links|length }})</h3>
                            <div class="links-grid">
                                {% for link in role_links %}
                                <div class="link-card">
                                    <div class="link-header">
                                        <div class="link-icon">
                                            <i class="{{ link.icon or 'fas fa-link' }}"></i>
                                        </div>
                                        <div class="link-info">
                                            <h4>{{ link.title }}</h4>
                                            <span>{{ role|upper }}</span>
                                        </div>
                                    </div>
                                    <div class="link-url">
                                        <i class="fas fa-external-link-alt"></i> {{ link.url }}
                                    </div>
                                    <div class="link-actions">
                                        <a href="{{ link.url }}" target="_blank" class="btn btn-small">
                                            <i class="fas fa-external-link-alt"></i> Visit
                                        </a>
                                        <form method="POST" style="flex: 1;">
                                            <button type="submit" name="delete" value="{{ link.id }}" 
                                                    class="btn btn-small btn-danger"
                                                    onclick="return confirm('Are you sure you want to delete this link?')">
                                                <i class="fas fa-trash"></i> Delete
                                            </button>
                                        </form>
                                    </div>
                                </div>
                                {% endfor %}
                            </div>
                        </div>
                        {% endif %}
                    {% endfor %}
                {% else %}
                <div style="text-align: center; padding: 3rem; color: #b0b2d0;">
                    <i class="fas fa-link" style="font-size: 3rem; opacity: 0.5; margin-bottom: 1rem;"></i>
                    <h3>No Links Yet</h3>
                    <p>Add some links to get started!</p>
                </div>
                {% endif %}
            </div>
        </div>
        
        <script>
            function updateIconPreview(iconClass) {
                const preview = document.getElementById('icon-preview');
                const text = document.getElementById('icon-text');
                
                if (iconClass.trim() === '') {
                    iconClass = 'fas fa-link';
                }
                
                // Clear existing classes and add new ones
                preview.className = '';
                preview.classList.add(...iconClass.split(' '));
                text.textContent = iconClass || 'fas fa-link';
            }
            
            // Initialize icon preview
            document.addEventListener('DOMContentLoaded', function() {
                updateIconPreview('fas fa-link');
            });
        </script>
    </body>
    </html>
    '''
    
    return render_template_string(manage_template, links=links)

# Edit Content (Simple version - can be expanded)
@app.route('/admin/edit/<role>')
def edit_content(role):
    if 'user_id' not in session or not session.get('is_admin'):
        return redirect('/login')
    
    return f'<h1>Edit {role} Content</h1><p>This page would allow editing of {role} content.</p>'

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)