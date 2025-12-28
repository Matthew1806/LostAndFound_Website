"""
Database initialization and admin user creation script
Run this after setting up your environment
"""

from app import create_app, db
from models import User
import sys

def create_admin():
    """Create an admin user for testing"""
    print("\n🎓 BatStateU Lost & Found - Create Admin User")
    print("=" * 50)
    
    app = create_app()
    
    with app.app_context():
        # Ensure all tables are created with latest schema
        db.create_all()
        
        # Check if admin already exists
        admin = User.query.filter_by(email='admin@batstateU.edu.ph').first()
        if admin:
            print("⚠️  Admin user already exists!")
            return False
        
        # Create admin
        admin = User(
            email='admin@batstateU.edu.ph',
            first_name='Admin',
            last_name='User',
            phone='+63 9000 000 000',
            student_id='ADMIN-001',
            role='admin',
            is_verified=True
        )
        admin.set_password('admin123')
        
        db.session.add(admin)
        db.session.commit()
        
        print("\n✅ Admin user created successfully!")
        print("\nLogin credentials:")
        print("  Email: admin@batstateU.edu.ph")
        print("  Password: admin123")
        print("\n⚠️  Change the password after first login!")
        
        return True

def create_sample_users():
    """Create sample student users for testing"""
    print("\n👥 Creating sample student users...")
    
    app = create_app()
    
    with app.app_context():
        sample_users = [
            {
                'email': 'student1@batstateU.edu',
                'password': 'student123',
                'first_name': 'Maria',
                'last_name': 'Dela Cruz',
                'student_id': '2021-0001',
            },
            {
                'email': 'student2@batstateU.edu',
                'password': 'student123',
                'first_name': 'Juan',
                'last_name': 'Santos',
                'student_id': '2021-0002',
            },
        ]
        
        for user_data in sample_users:
            if User.query.filter_by(email=user_data['email']).first():
                print(f"  ⚠️  {user_data['email']} already exists")
                continue
            
            user = User(
                email=user_data['email'],
                first_name=user_data['first_name'],
                last_name=user_data['last_name'],
                student_id=user_data['student_id'],
                role='student',
                is_verified=True
            )
            user.set_password(user_data['password'])
            
            db.session.add(user)
            print(f"  ✓ Created {user_data['email']}")
        
        # Commit all users at once
        db.session.commit()
        print("\n✅ Sample users created!")

if __name__ == '__main__':
    print("\n" + "=" * 50)
    print("🎓 Database Initialization")
    print("=" * 50)
    
    # Create admin
    create_admin()
    
    # Create sample users
    if len(sys.argv) > 1 and sys.argv[1] == '--samples':
        create_sample_users()
    
    print("\n" + "=" * 50)
    print("✅ Database initialization complete!")
    print("=" * 50 + "\n")
