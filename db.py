import os
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Union
from pymongo import MongoClient, errors
from pymongo.database import Database as MongoDatabase
from pymongo.collection import Collection
from vars import *
import colorama
from colorama import Fore, Style
import time
import certifi
from typing_extensions import Literal

# Init colors for Windows
colorama.init()

class Database:
    def __init__(self, max_retries: int = 3, retry_delay: float = 2.0):
        """
        Initialize MongoDB connection with retry logic
        
        Args:
            max_retries: Maximum connection attempts
            retry_delay: Delay between retries in seconds
        """
        self._print_startup_message()
        self.client: Optional[MongoClient] = None
        self.db: Optional[MongoDatabase] = None
        self.users: Optional[Collection] = None
        self.settings: Optional[Collection] = None
        self._upload_job_indexes_ready = False
        
        self._connect_with_retry(max_retries, retry_delay)
        
    def _connect_with_retry(self, max_retries: int, retry_delay: float):
        """Establish MongoDB connection with retry mechanism"""
        for attempt in range(1, max_retries + 1):
            try:
                print(f"{Fore.YELLOW}⌛ Attempt {attempt}/{max_retries}: Connecting to MongoDB...{Style.RESET_ALL}")
                
                # Enhanced connection parameters
                self.client = MongoClient(
                    MONGO_URL,
                    serverSelectionTimeoutMS=20000,
                    connectTimeoutMS=20000,
                    socketTimeoutMS=30000,
                    tlsCAFile=certifi.where(),
                    retryWrites=True,
                    retryReads=True
                )
                
                # Test connection
                self.client.server_info()
                
                # Initialize database and collections
                self.db = self.client.get_database('ugdev_db')
                self.users = self.db['users']
                self.settings = self.db['user_settings']
                
                print(f"{Fore.GREEN}✓ MongoDB Connected Successfully!{Style.RESET_ALL}")
                self._initialize_database()
                return
                
            except errors.ServerSelectionTimeoutError as e:
                print(f"{Fore.RED}✕ Connection attempt {attempt} failed: {str(e)}{Style.RESET_ALL}")
                if attempt < max_retries:
                    time.sleep(retry_delay)
                else:
                    raise ConnectionError(f"Failed to connect to MongoDB after {max_retries} attempts") from e
            except Exception as e:
                print(f"{Fore.RED}✕ Unexpected error during connection: {str(e)}{Style.RESET_ALL}")
                raise

    def _print_startup_message(self):
        """Print formatted startup message"""
        print(f"\n{Fore.CYAN}{'='*50}")
        print(f"{Fore.CYAN}🚀 UGDEV 2.0 Uploader Bot - Database Initialization")
        print(f"{'='*50}{Style.RESET_ALL}\n")

    def _initialize_database(self):
        """Initialize database indexes and perform migrations"""
        print(f"{Fore.YELLOW}⌛ Setting up database...{Style.RESET_ALL}")
        
        try:
            # Create indexes with error handling
            self._create_indexes()
            print(f"{Fore.GREEN}✓ Database indexes created!{Style.RESET_ALL}")
            
            # Run migrations
            self._migrate_existing_users()
            
            print(f"{Fore.GREEN}✓ Database initialization complete!{Style.RESET_ALL}\n")
        except Exception as e:
            print(f"{Fore.RED}⚠ Database initialization error: {str(e)}{Style.RESET_ALL}")
            raise

    def _create_indexes(self):
        """Create necessary indexes with error handling"""
        index_results = []
        
        try:
            # Compound index for users collection
            self.users.create_index(
                [("bot_username", 1), ("user_id", 1)], 
                unique=True,
                name="user_identity"
            )
            index_results.append("users compound index")
        except Exception as e:
            print(f"{Fore.YELLOW}⚠ Could not create users compound index: {str(e)}{Style.RESET_ALL}")

        try:
            # Single field index for settings
            self.settings.create_index(
                [("user_id", 1)],
                unique=True,
                name="user_settings"
            )
            index_results.append("settings index")
        except Exception as e:
            print(f"{Fore.YELLOW}⚠ Could not create settings index: {str(e)}{Style.RESET_ALL}")

        try:
            # TTL index for expiry dates
            self.users.create_index(
                "expiry_date",
                name="user_expiry",
                expireAfterSeconds=0  # Documents will be deleted at expiry_date
            )
            index_results.append("expiry TTL index")
        except Exception as e:
            print(f"{Fore.YELLOW}⚠ Could not create expiry index: {str(e)}{Style.RESET_ALL}")
            
        return index_results

    def _migrate_existing_users(self):
        """Migrate existing users to new schema if needed"""
        try:
            update_result = self.users.update_many(
                {"bot_username": {"$exists": False}},
                {"$set": {"bot_username": "ugdevbot"}}
            )
            
            if update_result.modified_count > 0:
                print(f"{Fore.YELLOW}⚠ Migrated {update_result.modified_count} users to new schema{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}⚠ Could not migrate users: {str(e)}{Style.RESET_ALL}")

    def get_user(self, user_id: int, bot_username: str = "ugdevbot") -> Optional[dict]:
        """
        Retrieve a user document
        
        Args:
            user_id: Telegram user ID
            bot_username: Bot username (default: "ugdevbot")
            
        Returns:
            User document or None if not found
        """
        try:
            return self.users.find_one({
                "user_id": user_id,
                "bot_username": bot_username
            })
        except Exception as e:
            print(f"{Fore.RED}Error getting user {user_id}: {str(e)}{Style.RESET_ALL}")
            return None

    def is_user_authorized(self, user_id: int, bot_username: str = "ugdevbot") -> bool:
        """
        Check if user is authorized (admin or has valid subscription)
        
        Args:
            user_id: Telegram user ID
            bot_username: Bot username
            
        Returns:
            True if authorized, False otherwise
        """
        try:
            # First check if user is admin/owner
            if user_id == OWNER_ID or user_id in ADMINS:
                return True
                
            # Then check subscription status
            user = self.get_user(user_id, bot_username)
            if not user:
                return False
                
            expiry = user.get('expiry_date')
            if not expiry:
                return False
                
            # Handle string expiry dates (backward compatibility)
            if isinstance(expiry, str):
                expiry = datetime.strptime(expiry, "%Y-%m-%d %H:%M:%S")
                
            return expiry > datetime.now()
            
        except Exception as e:
            print(f"{Fore.RED}Authorization error for {user_id}: {str(e)}{Style.RESET_ALL}")
            return False

    def add_user(self, user_id: int, name: str, days: int, 
                bot_username: str = "ugdevbot") -> tuple[bool, Optional[datetime]]:
        """
        Add or update a user in the database
        
        Args:
            user_id: Telegram user ID
            name: User's display name
            days: Subscription duration in days
            bot_username: Bot username
            
        Returns:
            Tuple of (success, expiry_date)
        """
        try:
            expiry_date = datetime.now() + timedelta(days=days)
            update_result = self.users.update_one(
                {"user_id": user_id, "bot_username": bot_username},
                {"$set": {
                    "name": name,
                    "expiry_date": expiry_date,
                    "added_date": datetime.now(),
                    "last_updated": datetime.now()
                }},
                upsert=True
            )
            
            if update_result.upserted_id or update_result.modified_count > 0:
                return True, expiry_date
            return False, None
            
        except Exception as e:
            print(f"{Fore.RED}Add user error for {user_id}: {str(e)}{Style.RESET_ALL}")
            return False, None

    def remove_user(self, user_id: int, bot_username: str = "ugdevbot") -> bool:
        """
        Remove a user from the database
        
        Args:
            user_id: Telegram user ID
            bot_username: Bot username
            
        Returns:
            True if user was deleted, False otherwise
        """
        try:
            result = self.users.delete_one({
                "user_id": user_id,
                "bot_username": bot_username
            })
            return result.deleted_count > 0
        except Exception as e:
            print(f"{Fore.RED}Remove user error for {user_id}: {str(e)}{Style.RESET_ALL}")
            return False

    def list_users(self, bot_username: str = "ugdevbot") -> List[dict]:
        """
        List all users for a specific bot
        
        Args:
            bot_username: Bot username to filter by
            
        Returns:
            List of user documents
        """
        try:
            return list(self.users.find(
                {"bot_username": bot_username},
                {"_id": 0, "name": 1, "user_id": 1, "expiry_date": 1}
            ))
        except Exception as e:
            print(f"{Fore.RED}List users error: {str(e)}{Style.RESET_ALL}")
            return []

    def is_admin(self, user_id: int) -> bool:
        """
        Check if user is admin or owner
        
        Args:
            user_id: Telegram user ID
            
        Returns:
            True if admin/owner, False otherwise
        """
        try:
            is_admin = user_id == OWNER_ID or user_id in ADMINS
            if is_admin:
                print(f"{Fore.GREEN}✓ Admin/Owner {user_id} verified{Style.RESET_ALL}")
            return is_admin
        except Exception as e:
            print(f"{Fore.RED}Admin check error: {str(e)}{Style.RESET_ALL}")
            return False
    def get_log_channel(self, bot_username: str):
        """Get the log channel ID for a specific bot"""
        try:
            settings = self.db.bot_settings.find_one({"bot_username": bot_username})
            if settings and 'log_channel' in settings:
                return settings['log_channel']
            return None
        except Exception as e:
            print(f"Error getting log channel: {str(e)}")
            return None

    def set_log_channel(self, bot_username: str, channel_id: int):
        """Set the log channel ID for a specific bot"""
        try:
            self.db.bot_settings.update_one(
                {"bot_username": bot_username},
                {"$set": {"log_channel": channel_id}},
                upsert=True
            )
            return True
        except Exception as e:
            print(f"Error setting log channel: {str(e)}")
            return False
            
    def list_bot_usernames(self) -> List[str]:
        """
        Get distinct bot usernames from users collection
        
        Returns:
            List of bot usernames
        """
        try:
            usernames = self.users.distinct("bot_username")
            return usernames if usernames else ["ugdevbot"]
        except Exception as e:
            print(f"{Fore.RED}List bot usernames error: {str(e)}{Style.RESET_ALL}")
            return ["ugdevbot"]


    # Persistent resumable uploader jobs (links are stored as separate documents
    # to avoid MongoDB's 16 MB per-document limit).
    def _upload_jobs(self):
        jobs = self.db["upload_jobs"]
        items = self.db["upload_job_items"]
        if not self._upload_job_indexes_ready:
            jobs.create_index([("user_id", 1), ("bot_username", 1), ("status", 1), ("updated_at", -1)], name="upload_job_lookup")
            items.create_index([("job_id", 1), ("index", 1)], unique=True, name="upload_job_item")
            jobs.create_index("expires_at", expireAfterSeconds=0, name="upload_job_expiry")
            items.create_index("expires_at", expireAfterSeconds=0, name="upload_job_item_expiry")
            self._upload_job_indexes_ready = True
        return jobs, items

    def create_upload_job(self, job: dict, links: list) -> bool:
        jobs = items = None
        job_id = str(job.get("job_id", ""))
        try:
            jobs, items = self._upload_jobs()
            now = datetime.utcnow()
            document = dict(job)
            document.update({"created_at": now, "updated_at": now, "status": "running"})
            jobs.insert_one(document)
            if links:
                items.insert_many([
                    {"job_id": document["job_id"], "index": idx + 1,
                     "name": str(item[0]), "url": str(item[1]), "status": "pending"}
                    for idx, item in enumerate(links)
                ], ordered=True)
            return True
        except Exception as e:
            print(f"Create resumable job error: {e}")
            # Roll back partial job creation so a truncated TXT is never resumed.
            try:
                if items is not None:
                    items.delete_many({"job_id": job_id})
                if jobs is not None:
                    jobs.delete_one({"job_id": job_id})
            except Exception as cleanup_error:
                print(f"Resumable job rollback error: {cleanup_error}")
            return False

    def get_upload_job(self, job_id: str, user_id: int, bot_username: str):
        try:
            jobs, _ = self._upload_jobs()
            return jobs.find_one({"job_id": str(job_id), "user_id": int(user_id),
                                  "bot_username": bot_username,
                                  "status": {"$in": ["running", "paused"]}})
        except Exception as e:
            print(f"Get resumable job error: {e}")
            return None

    def get_latest_upload_job(self, user_id: int, bot_username: str):
        try:
            jobs, _ = self._upload_jobs()
            return jobs.find_one({"user_id": int(user_id), "bot_username": bot_username,
                                  "status": {"$in": ["running", "paused"]}},
                                 sort=[("updated_at", -1)])
        except Exception as e:
            print(f"Get latest resumable job error: {e}")
            return None

    def get_running_upload_jobs(self, bot_username=None):
        try:
            jobs, _ = self._upload_jobs()
            query = {"status": "running"}
            if bot_username:
                query["bot_username"] = bot_username
            return list(jobs.find(query).sort("updated_at", 1))
        except Exception as e:
            print(f"List resumable jobs error: {e}")
            return []

    def get_upload_links(self, job_id: str):
        try:
            _, items = self._upload_jobs()
            return [[row["name"], row["url"]] for row in items.find(
                {"job_id": str(job_id)}).sort("index", 1)]
        except Exception as e:
            print(f"Get resumable job links error: {e}")
            return []

    def get_upload_item_statuses(self, job_id: str):
        try:
            _, items = self._upload_jobs()
            return {int(row["index"]): row.get("status", "pending")
                    for row in items.find({"job_id": str(job_id)}, {"index": 1, "status": 1})}
        except Exception as e:
            print(f"Get resumable item states error: {e}")
            return {}

    def record_upload_message(self, job_id: str, index: int, message_id: int,
                              title: str, kind: str, chat_id: int) -> bool:
        """Persist the Telegram post needed to build a clickable batch index."""
        try:
            _, items = self._upload_jobs()
            items.update_one(
                {"job_id": str(job_id), "index": int(index)},
                {"$set": {"message_id": int(message_id), "title": str(title)[:240],
                          "kind": str(kind), "chat_id": int(chat_id),
                          "index_saved_at": datetime.utcnow()}}
            )
            return True
        except Exception as e:
            print(f"Record uploaded message error: {e}")
            return False

    def get_upload_index_items(self, job_id: str):
        try:
            _, items = self._upload_jobs()
            return list(items.find(
                {"job_id": str(job_id), "message_id": {"$exists": True}},
                {"_id": 0, "index": 1, "message_id": 1, "title": 1,
                 "kind": 1, "chat_id": 1}
            ).sort("index", 1))
        except Exception as e:
            print(f"Get upload index items error: {e}")
            return []

    def mark_upload_item(self, job_id: str, index: int, status: str):
        try:
            jobs, items = self._upload_jobs()
            now = datetime.utcnow()
            items.update_one({"job_id": str(job_id), "index": int(index)},
                             {"$set": {"status": status, "updated_at": now}})
            next_index = int(index) if status == "processing" else int(index) + 1
            jobs.update_one({"job_id": str(job_id)},
                            {"$set": {"current_index": next_index,
                                      "updated_at": now}})
            return True
        except Exception as e:
            print(f"Update resumable item error: {e}")
            return False

    def update_upload_job(self, job_id: str, fields: dict):
        try:
            jobs, _ = self._upload_jobs()
            fields = dict(fields)
            fields["updated_at"] = datetime.utcnow()
            jobs.update_one({"job_id": str(job_id)}, {"$set": fields})
            return True
        except Exception as e:
            print(f"Update resumable job error: {e}")
            return False

    def complete_upload_job(self, job_id: str, status: str = "completed"):
        try:
            jobs, items = self._upload_jobs()
            now = datetime.utcnow()
            expires_at = now + timedelta(days=30)
            jobs.update_one({"job_id": str(job_id)},
                            {"$set": {"status": status, "completed_at": now,
                                      "expires_at": expires_at, "updated_at": now}})
            items.update_many({"job_id": str(job_id)},
                              {"$set": {"expires_at": expires_at}})
            return True
        except Exception as e:
            print(f"Complete resumable job error: {e}")
            return False

    async def cleanup_expired_users(self, bot) -> int:
        """
        Clean up expired users and notify them
        
        Args:
            bot: Telegram bot instance
            
        Returns:
            Number of users removed
        """
        try:
            current_time = datetime.now()
            expired_users = self.users.find({
                "expiry_date": {"$lt": current_time},
                "user_id": {"$nin": [OWNER_ID] + ADMINS}
            })

            removed_count = 0
            for user in expired_users:
                try:
                    # Notify user
                    await bot.send_message(
                        user["user_id"],
                        f"**⚠️ Your subscription has expired!**\n\n"
                        f"• Name: {user['name']}\n"
                        f"• Expired on: {user['expiry_date'].strftime('%d-%m-%Y')}\n\n"
                        f"Contact admin to renew your subscription."
                    )
                    
                    # Remove user
                    self.users.delete_one({"_id": user["_id"]})
                    removed_count += 1

                    # Log to admins
                    log_msg = (
                        f"**🚫 Removed Expired User**\n\n"
                        f"• Name: {user['name']}\n"
                        f"• ID: {user['user_id']}\n"
                        f"• Expired on: {user['expiry_date'].strftime('%d-%m-%Y')}"
                    )
                    for admin in ADMINS + [OWNER_ID]:
                        try:
                            await bot.send_message(admin, log_msg)
                        except:
                            continue

                except Exception as e:
                    print(f"{Fore.YELLOW}Error processing user {user['user_id']}: {str(e)}{Style.RESET_ALL}")
                    continue

            return removed_count

        except Exception as e:
            print(f"{Fore.RED}Cleanup error: {str(e)}{Style.RESET_ALL}")
            return 0

    def get_user_expiry_info(self, user_id: int, bot_username: str = "ugdevbot") -> Optional[dict]:
        """
        Get user's subscription expiry information
        
        Args:
            user_id: Telegram user ID
            bot_username: Bot username
            
        Returns:
            Dictionary with expiry info or None if not found
        """
        try:
            user = self.get_user(user_id, bot_username)
            if not user:
                return None

            expiry = user.get('expiry_date')
            if not expiry:
                return None

            if isinstance(expiry, str):
                expiry = datetime.strptime(expiry, "%Y-%m-%d %H:%M:%S")

            days_left = (expiry - datetime.now()).days

            return {
                "name": user.get('name', 'Unknown'),
                "user_id": user_id,
                "expiry_date": expiry.strftime("%d-%m-%Y"),
                "days_left": days_left,
                "added_date": user.get('added_date', 'Unknown'),
                "is_active": days_left > 0
            }

        except Exception as e:
            print(f"{Fore.RED}Get expiry info error for {user_id}: {str(e)}{Style.RESET_ALL}")
            return None

    def close(self):
        """Close MongoDB connection"""
        if self.client:
            self.client.close()
            print(f"{Fore.YELLOW}✓ MongoDB connection closed{Style.RESET_ALL}")

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - close connection"""
        self.close()

# 🔰 Startup Message
print(f"\n{Fore.CYAN}{'='*50}")
print(f"🤖 Initializing UGDEV Uploader Bot Database")
print(f"{'='*50}{Style.RESET_ALL}\n")

# 🔌 Connect to DB with error handling
try:
    db = Database(max_retries=3, retry_delay=2)
except Exception as e:
    print(f"{Fore.RED}✕ Fatal Error: DB initialization failed!{Style.RESET_ALL}")
    raise
