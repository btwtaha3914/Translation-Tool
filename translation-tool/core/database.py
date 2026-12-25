"""
SQLite Database for Translation History & Favorites
"""
import sqlite3
from datetime import datetime
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class Database:
    """Professional database handler with history & analytics"""
    
    def __init__(self, db_path):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._create_tables()
    
    def _get_connection(self):
        return sqlite3.connect(self.db_path)
    
    def _create_tables(self):
        """Create necessary tables"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Translation history
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_text TEXT NOT NULL,
                    translated_text TEXT NOT NULL,
                    source_lang TEXT NOT NULL,
                    target_lang TEXT NOT NULL,
                    provider TEXT,
                    is_favorite INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # User settings
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            ''')
            
            conn.commit()
            logger.info("Database initialized successfully")
    
    def add_translation(self, source_text, translated_text, source_lang, target_lang, provider):
        """Save a translation to history"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO history (source_text, translated_text, source_lang, target_lang, provider)
                VALUES (?, ?, ?, ?, ?)
            ''', (source_text, translated_text, source_lang, target_lang, provider))
            conn.commit()
            return cursor.lastrowid
    
    def get_history(self, limit=50):
        """Get recent translations"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM history ORDER BY created_at DESC LIMIT ?
            ''', (limit,))
            return cursor.fetchall()
    
    def get_favorites(self):
        """Get all favorite translations"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM history WHERE is_favorite = 1')
            return cursor.fetchall()
    
    def toggle_favorite(self, translation_id):
        """Toggle favorite status"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE history SET is_favorite = NOT is_favorite WHERE id = ?
            ''', (translation_id,))
            conn.commit()
    
    def delete_translation(self, translation_id):
        """Delete a translation"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM history WHERE id = ?', (translation_id,))
            conn.commit()
    
    def clear_history(self):
        """Clear all history (keep favorites)"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM history WHERE is_favorite = 0')
            conn.commit()
    
    def get_analytics(self):
        """Get usage statistics"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Total translations
            cursor.execute('SELECT COUNT(*) FROM history')
            total = cursor.fetchone()[0]
            
            # Most used target languages
            cursor.execute('''
                SELECT target_lang, COUNT(*) as count 
                FROM history GROUP BY target_lang ORDER BY count DESC LIMIT 5
            ''')
            top_languages = cursor.fetchall()
            
            # Favorites count
            cursor.execute('SELECT COUNT(*) FROM history WHERE is_favorite = 1')
            favorites = cursor.fetchone()[0]
            
            return {
                "total_translations": total,
                "top_languages": top_languages,
                "favorites_count": favorites
            }