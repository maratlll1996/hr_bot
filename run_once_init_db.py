from app.db import engine, Base
import app.models  # важно: импортирует модели

Base.metadata.create_all(engine)
print("DB initialized: tables created")
