from database import engine, Base
import models

def create_tables():
    print("Creating Customer360 database tables...")

    Base.metadata.create_all(bind=engine)

    print("All database tables created successfully!")

    print("\nCreated tables:")

    for table_name in Base.metadata.tables:
        print(f" - {table_name}")


if __name__ == "__main__":
    create_tables()