"""
Script to create sample data for testing
Generates 15 sample lost/found items and reports
"""

from app import create_app, db
from models import User, FoundItem, LostItem
from datetime import datetime, timedelta
import random

def create_sample_data():
    """Create sample lost and found items"""
    
    app = create_app()
    
    with app.app_context():
        # Ensure all tables are created with latest schema
        db.create_all()
        
        # Create additional student users
        students = []
        student_names = [
            ('Carlo', 'Santos', '2021-0003'),
            ('Ana', 'Rodriguez', '2021-0004'),
            ('Miguel', 'Garcia', '2021-0005'),
            ('Sofia', 'Lopez', '2021-0006'),
            ('Ramon', 'Reyes', '2021-0007'),
        ]
        
        for first, last, student_id in student_names:
            user = User.query.filter_by(email=f'{first.lower()}@batstateU.edu').first()
            if not user:
                user = User(
                    email=f'{first.lower()}@batstateU.edu',
                    first_name=first,
                    last_name=last,
                    student_id=student_id,
                    role='student',
                    is_verified=True
                )
                user.set_password('student123')
                db.session.add(user)
                print(f"  ✓ Created {first} {last}")
            students.append(user)
        
        db.session.commit()
        
        # Get admin and existing students
        admin = User.query.filter_by(email='admin@batstateU.edu').first()
        all_students = User.query.filter_by(role='student').all()
        
        print(f"\n📦 Creating sample found items and lost reports...")
        
        categories = ['electronics', 'documents', 'bags_wallets', 'keys', 'clothing', 'accessories']
        locations = ['Library', 'Cafeteria', 'Gym', 'Basketball Court', 'Science Building', 'Computer Lab', 'Student Center']
        colors = ['Black', 'Red', 'Blue', 'Silver', 'White', 'Brown', 'Pink']
        
        # Create 8 found items
        found_items_data = [
            ('electronics', 'Black', 'iPhone 12', 'Library'),
            ('documents', 'White', 'ID and Student Card', 'Cafeteria'),
            ('bags_wallets', 'Brown', 'Leather Wallet', 'Gym'),
            ('keys', 'Silver', 'House Keys', 'Basketball Court'),
            ('clothing', 'Blue', 'BatStateU Jacket', 'Science Building'),
            ('accessories', 'Pink', 'AirPods Pro', 'Computer Lab'),
            ('documents', 'White', 'Exam Papers', 'Student Center'),
            ('bags_wallets', 'Black', 'School Bag', 'Library'),
        ]
        
        found_items = []
        for i, (category, color, description, location) in enumerate(found_items_data):
            days_ago = random.randint(1, 30)
            date_found = datetime.now() - timedelta(days=days_ago)
            
            item = FoundItem(
                category=category,
                color=color,
                description=description,
                location_found=location,
                date_found=date_found,
                status='found'
            )
            db.session.add(item)
            found_items.append(item)
            print(f"  ✓ Found: {description} at {location}")
        
        db.session.commit()
        
        # Create 7 lost reports
        lost_reports_data = [
            ('electronics', 'Black', 'iPhone 12', 'Library', 'My iPhone 12 is missing from the library'),
            ('documents', 'White', 'ID Card', 'Cafeteria', 'Lost my BatStateU ID at the cafeteria'),
            ('bags_wallets', 'Brown', 'Wallet', 'Gym', 'Brown leather wallet with cash inside'),
            ('keys', 'Silver', 'House Keys', 'Basketball Court', 'Silver keychain with house keys'),
            ('clothing', 'Blue', 'School Jacket', 'Science Building', 'Blue BatStateU jacket, size M'),
            ('accessories', 'Pink', 'AirPods', 'Computer Lab', 'Pink AirPods Pro in case'),
            ('documents', 'White', 'Test Papers', 'Student Center', 'Important exam papers for midterms'),
        ]
        
        lost_reports = []
        for user in random.sample(all_students, min(7, len(all_students))):
            category, color, item_name, location, description = random.choice(lost_reports_data)
            
            days_ago = random.randint(1, 30)
            date_lost = datetime.now() - timedelta(days=days_ago)
            
            report = LostItem(
                user_id=user.id,
                category=category,
                color=color,
                location=location,
                date_lost=date_lost,
                description=description,
                status='reported'
            )
            db.session.add(report)
            lost_reports.append(report)
            print(f"  ✓ Report: {item_name} by {user.first_name} {user.last_name}")
        
        db.session.commit()
        
        print(f"\n✅ Sample data created successfully!")
        print(f"   - {len(found_items)} Found Items")
        print(f"   - {len(lost_reports)} Lost Reports")
        print(f"   - {len(all_students)} Student Users")
        print(f"\n📊 Data is ready for testing!")

if __name__ == '__main__':
    print("\n" + "=" * 50)
    print("🎓 Creating Sample Data")
    print("=" * 50)
    
    create_sample_data()
    
    print("\n" + "=" * 50)
    print("✅ Complete!")
    print("=" * 50 + "\n")
