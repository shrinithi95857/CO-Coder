from datetime import datetime
try:
    from bson import ObjectId
    BSON_AVAILABLE = True
except ImportError:
    BSON_AVAILABLE = False
import random
import os
import json
import uuid as uuid_lib

# Predefined colors for user cursors
CURSOR_COLORS = [
    '#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7',
    '#DDA0DD', '#98D8C8', '#F7DC6F', '#BB8FCE', '#85C1E9',
    '#F8B500', '#00CED1', '#FF69B4', '#32CD32', '#FF8C00'
]

def get_random_color():
    return random.choice(CURSOR_COLORS)

class UserModel:
    def __init__(self, db):
        self.collection = db['users']
    
    def create_user(self, username, email=None):
        user = {
            'username': username,
            'email': email,
            'color': get_random_color(),
            'created_at': datetime.utcnow()
        }
        result = self.collection.insert_one(user)
        user['_id'] = str(result.inserted_id)
        return user
    
    def get_user(self, user_id):
        if BSON_AVAILABLE:
            try:
                user = self.collection.find_one({'_id': ObjectId(user_id)})
            except:
                user = self.collection.find_one({'_id': user_id})
        else:
            user = self.collection.find_one({'_id': user_id})
        if user:
            user['_id'] = str(user['_id'])
        return user
    
    def get_user_by_username(self, username):
        user = self.collection.find_one({'username': username})
        if user:
            user['_id'] = str(user['_id'])
        return user
    
    def get_or_create_user(self, username):
        user = self.get_user_by_username(username)
        if not user:
            user = self.create_user(username)
        return user
    
    def update_color(self, user_id, color):
        if BSON_AVAILABLE:
            try:
                self.collection.update_one(
                    {'_id': ObjectId(user_id)},
                    {'$set': {'color': color}}
                )
            except:
                self.collection.update_one(
                    {'_id': user_id},
                    {'$set': {'color': color}}
                )
        else:
            self.collection.update_one(
                {'_id': user_id},
                {'$set': {'color': color}}
            )

class ProjectModel:
    def __init__(self, db):
        self.collection = db['projects']
    
    def create_project(self, name, owner_id, language='javascript'):
        project = {
            'name': name,
            'owner_id': owner_id,
            'collaborators': [owner_id],
            'language': language,
            'global_content': '// Start coding here...\n',
            'local_drafts': {},  # {user_id: content}
            'file_system': {
                'root': {
                    'type': 'folder',
                    'name': 'root',
                    'children': {
                        'src': {
                            'type': 'folder',
                            'name': 'src',
                            'children': {
                                f'main.{self.get_file_extension(language)}': {
                                    'type': 'file',
                                    'name': f'main.{self.get_file_extension(language)}',
                                    'content': self.get_default_content(language),
                                    'language': language
                                }
                            }
                        }
                    }
                }
            },
            'created_at': datetime.utcnow(),
            'updated_at': datetime.utcnow()
        }
        result = self.collection.insert_one(project)
        project['_id'] = str(result.inserted_id)
        return project
    
    def get_file_extension(self, language):
        extensions = {
            'javascript': 'js',
            'python': 'py',
            'java': 'java',
            'cpp': 'cpp',
            'c': 'c',
            'html': 'html',
            'css': 'css',
            'json': 'json',
            'md': 'md'
        }
        return extensions.get(language, 'txt')
    
    def get_default_content(self, language):
        defaults = {
            'javascript': '// JavaScript main file\nconsole.log("Hello World!");',
            'python': '# Python main file\nprint("Hello World!")',
            'java': '// Java main file\npublic class Main {\n    public static void main(String[] args) {\n        System.out.println("Hello World!");\n    }\n}',
            'cpp': '// C++ main file\n#include <iostream>\nusing namespace std;\n\nint main() {\n    cout << "Hello World!" << endl;\n    return 0;\n}',
            'c': '// C main file\n#include <stdio.h>\n\nint main() {\n    printf("Hello World!\\n");\n    return 0;\n}',
            'html': '<!DOCTYPE html>\n<html>\n<head>\n    <title>Hello World</title>\n</head>\n<body>\n    <h1>Hello World!</h1>\n</body>\n</html>',
            'css': '/* CSS main file */\nbody {\n    font-family: Arial, sans-serif;\n}',
            'json': '{\n  "message": "Hello World!"\n}',
            'md': '# Hello World\n\nWelcome to your markdown file.'
        }
        return defaults.get(language, '// Start coding here...')
    
    def get_project(self, project_id):
        if BSON_AVAILABLE:
            try:
                project = self.collection.find_one({'_id': ObjectId(project_id)})
            except:
                project = self.collection.find_one({'_id': project_id})
        else:
            project = self.collection.find_one({'_id': project_id})
        if project:
            project['_id'] = str(project['_id'])
        return project
    
    def get_all_projects(self):
        projects = list(self.collection.find())
        for p in projects:
            p['_id'] = str(p['_id'])
        return projects
    
    def get_user_projects(self, user_id):
        projects = list(self.collection.find({'collaborators': user_id}))
        for p in projects:
            p['_id'] = str(p['_id'])
        return projects
    
    def update_global_content(self, project_id, content):
        if BSON_AVAILABLE:
            try:
                self.collection.update_one(
                    {'_id': ObjectId(project_id)},
                    {
                        '$set': {
                            'global_content': content,
                            'updated_at': datetime.utcnow()
                        }
                    }
                )
            except:
                self.collection.update_one(
                    {'_id': project_id},
                    {
                        '$set': {
                            'global_content': content,
                            'updated_at': datetime.utcnow()
                        }
                    }
                )
        else:
            self.collection.update_one(
                {'_id': project_id},
                {
                    '$set': {
                        'global_content': content,
                        'updated_at': datetime.utcnow()
                    }
                }
            )
    
    def update_local_draft(self, project_id, user_id, content):
        if BSON_AVAILABLE:
            try:
                self.collection.update_one(
                    {'_id': ObjectId(project_id)},
                    {
                        '$set': {
                            f'local_drafts.{user_id}': content,
                            'updated_at': datetime.utcnow()
                        }
                    }
                )
            except:
                self.collection.update_one(
                    {'_id': project_id},
                    {
                        '$set': {
                            f'local_drafts.{user_id}': content,
                            'updated_at': datetime.utcnow()
                        }
                    }
                )
        else:
            self.collection.update_one(
                {'_id': project_id},
                {
                    '$set': {
                        f'local_drafts.{user_id}': content,
                        'updated_at': datetime.utcnow()
                    }
                }
            )
    
    def get_local_draft(self, project_id, user_id):
        project = self.get_project(project_id)
        if project and 'local_drafts' in project:
            return project['local_drafts'].get(user_id)
        return None
    
    def clear_local_draft(self, project_id, user_id):
        if BSON_AVAILABLE:
            try:
                self.collection.update_one(
                    {'_id': ObjectId(project_id)},
                    {'$unset': {f'local_drafts.{user_id}': ''}}
                )
            except:
                self.collection.update_one(
                    {'_id': project_id},
                    {'$unset': {f'local_drafts.{user_id}': ''}}
                )
        else:
            self.collection.update_one(
                {'_id': project_id},
                {'$unset': {f'local_drafts.{user_id}': ''}}
            )
    
    def add_collaborator(self, project_id, user_id):
        if BSON_AVAILABLE:
            try:
                self.collection.update_one(
                    {'_id': ObjectId(project_id)},
                    {'$addToSet': {'collaborators': user_id}}
                )
            except:
                self.collection.update_one(
                    {'_id': project_id},
                    {'$addToSet': {'collaborators': user_id}}
                )
        else:
            # For file-based storage, we need to handle $addToSet manually
            project = self.get_project(project_id)
            if project and user_id not in project.get('collaborators', []):
                collaborators = project.get('collaborators', [])
                collaborators.append(user_id)
                self.collection.update_one(
                    {'_id': project_id},
                    {'$set': {'collaborators': collaborators}}
                )
    
    def update_language(self, project_id, language):
        if BSON_AVAILABLE:
            try:
                self.collection.update_one(
                    {'_id': ObjectId(project_id)},
                    {'$set': {'language': language}}
                )
            except:
                self.collection.update_one(
                    {'_id': project_id},
                    {'$set': {'language': language}}
                )
        else:
            self.collection.update_one(
                {'_id': project_id},
                {'$set': {'language': language}}
            )

class FileModel:
    def __init__(self, db):
        self.collection = db['projects']
    
    def get_file_system(self, project_id):
        if BSON_AVAILABLE:
            try:
                project = self.collection.find_one({'_id': ObjectId(project_id)})
            except (TypeError, Exception):
                project = self.collection.find_one({'_id': project_id})
        else:
            project = self.collection.find_one({'_id': project_id})
        if project:
            return project.get('file_system', {})
        return {}
    
    def update_file_system(self, project_id, file_system):
        if BSON_AVAILABLE:
            try:
                self.collection.update_one(
                    {'_id': ObjectId(project_id)},
                    {
                        '$set': {
                            'file_system': file_system,
                            'updated_at': datetime.utcnow()
                        }
                    }
                )
            except:
                self.collection.update_one(
                    {'_id': project_id},
                    {
                        '$set': {
                            'file_system': file_system,
                            'updated_at': datetime.utcnow()
                        }
                    }
                )
        else:
            self.collection.update_one(
                {'_id': project_id},
                {
                    '$set': {
                        'file_system': file_system,
                        'updated_at': datetime.utcnow()
                    }
                }
            )
    
    def create_file(self, project_id, path, name, content='', language='javascript'):
        file_system = self.get_file_system(project_id)
        
        # Navigate to the parent folder
        current = file_system.get('root', {})
        path_parts = [p for p in path.split('/') if p]
        
        for part in path_parts:
            if part in current.get('children', {}):
                current = current['children'][part]
            else:
                return None
        
        # Create the file
        if 'children' not in current:
            current['children'] = {}
        
        current['children'][name] = {
            'type': 'file',
            'name': name,
            'content': content,
            'language': language,
            'created_at': datetime.utcnow().isoformat()
        }
        
        self.update_file_system(project_id, file_system)
        return current['children'][name]
    
    def create_folder(self, project_id, path, name):
        file_system = self.get_file_system(project_id)
        
        # Navigate to the parent folder
        current = file_system.get('root', {})
        path_parts = [p for p in path.split('/') if p]
        
        for part in path_parts:
            if part in current.get('children', {}):
                current = current['children'][part]
            else:
                return None
        
        # Create the folder
        if 'children' not in current:
            current['children'] = {}
        
        current['children'][name] = {
            'type': 'folder',
            'name': name,
            'children': {},
            'created_at': datetime.utcnow().isoformat()
        }
        
        self.update_file_system(project_id, file_system)
        return current['children'][name]
    
    def get_file(self, project_id, file_path):
        file_system = self.get_file_system(project_id)
        current = file_system.get('root', {})
        path_parts = [p for p in file_path.split('/') if p]
        
        for part in path_parts:
            if part in current.get('children', {}):
                current = current['children'][part]
            else:
                return None
        
        return current if current.get('type') == 'file' else None
    
    def update_file(self, project_id, file_path, content):
        file_system = self.get_file_system(project_id)
        current = file_system.get('root', {})
        path_parts = [p for p in file_path.split('/') if p]
        
        for part in path_parts:
            if part in current.get('children', {}):
                current = current['children'][part]
            else:
                return False
        
        if current.get('type') == 'file':
            current['content'] = content
            current['updated_at'] = datetime.utcnow().isoformat()
            self.update_file_system(project_id, file_system)
            return True
        
        return False
    
    def delete_file_or_folder(self, project_id, file_path):
        file_system = self.get_file_system(project_id)
        current = file_system.get('root', {})
        path_parts = [p for p in file_path.split('/') if p]
        
        # Navigate to parent
        parent = current
        for part in path_parts[:-1]:
            if part in parent.get('children', {}):
                parent = parent['children'][part]
            else:
                return False
        
        # Delete the file/folder
        item_name = path_parts[-1]
        if item_name in parent.get('children', {}):
            del parent['children'][item_name]
            self.update_file_system(project_id, file_system)
            return True
        
        return False
    
    def get_file_tree(self, project_id):
        file_system = self.get_file_system(project_id)
        return file_system.get('root', {})

class VersionModel:
    def __init__(self, db):
        self.collection = db['versions']
    
    def create_version(self, project_id, content, captured_by, message=''):
        version = {
            'project_id': project_id,
            'content': content,
            'captured_by': captured_by,
            'message': message,
            'timestamp': datetime.utcnow()
        }
        result = self.collection.insert_one(version)
        version['_id'] = str(result.inserted_id)
        return version
    
    def get_project_versions(self, project_id):
        versions = list(self.collection.find(
            {'project_id': project_id}
        ))
        # Sort by timestamp manually for file-based storage
        versions.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
        for v in versions:
            v['_id'] = str(v['_id'])
        return versions
    
    def get_version(self, version_id):
        if BSON_AVAILABLE:
            try:
                version = self.collection.find_one({'_id': ObjectId(version_id)})
            except:
                version = self.collection.find_one({'_id': version_id})
        else:
            version = self.collection.find_one({'_id': version_id})
        if version:
            version['_id'] = str(version['_id'])
        return version
    
    def delete_version(self, version_id):
        if BSON_AVAILABLE:
            try:
                self.collection.delete_one({'_id': ObjectId(version_id)})
            except:
                self.collection.delete_one({'_id': version_id})
        else:
            self.collection.delete_one({'_id': version_id})
