from flask import Flask, request
from flask_cors import CORS
from flask_socketio import SocketIO, emit, join_room, leave_room
from pymongo import MongoClient
from config import Config
from routes import create_routes
import json, os
from dotenv import load_dotenv

# Load environment variables FIRST
load_dotenv()

app = Flask(__name__)
app.config.from_object(Config)
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# MongoDB connection
MONGO_URI = os.getenv("MONGO_URI")
if not MONGO_URI:
    print("❌ ERROR: MONGO_URI not found in .env file")
    exit(1)

# Try MongoDB connection first
try:
    client = MongoClient(MONGO_URI, 
                        serverSelectionTimeoutMS=5000,
                        connectTimeoutMS=5000,
                        socketTimeoutMS=5000)
    # Confirm connection
    client.admin.command('ping')
    print("✅ MongoDB connected successfully!")
    
    # Use a specific database name
    db = client['collaborative_editor']
    print(f"✅ Using database: collaborative_editor")
except Exception as e:
    print(f"❌ MongoDB connection error: {e}")
    print("⚠️  Falling back to local MongoDB instance...")
    try:
        # Fallback to local MongoDB
        fallback_uri = "mongodb://localhost:27017/collaborative_editor"
        client = MongoClient(fallback_uri)
        client.admin.command('ping')
        print("✅ Connected to local MongoDB successfully!")
        db = client['collaborative_editor']
    except Exception as fallback_error:
        print(f"❌ Failed to connect to local MongoDB: {fallback_error}")
        print("⚠️  Using file-based storage fallback...")
        
        # Create a simple file-based database fallback
        import json
        from datetime import datetime
        
        class FileDB:
            def __init__(self):
                self.data_file = 'database.json'
                try:
                    with open(self.data_file, 'r') as f:
                        self.data = json.load(f)
                except:
                    self.data = {
                        'users': {},
                        'projects': {},
                        'versions': {}
                    }
                    self.save()
            
            def save(self):
                with open(self.data_file, 'w') as f:
                    json.dump(self.data, f, indent=2, default=str)
            
            def get_collection(self, name):
                return FileCollection(self, name)
        
        class FileCollection:
            def __init__(self, db, name):
                self.db = db
                self.name = name
                self.collection = db.data[name]
            
            def insert_one(self, document):
                import uuid
                doc_id = str(uuid.uuid4())
                document['_id'] = doc_id
                self.collection[doc_id] = document
                self.db.save()
                return type('Result', (), {'inserted_id': doc_id})()
            
            def find_one(self, query):
                if '_id' in query:
                    doc_id = query['_id']
                    if isinstance(doc_id, str):
                        return self.collection.get(doc_id)
                elif 'username' in query:
                    username = query['username']
                    for doc in self.collection.values():
                        if doc.get('username') == username:
                            return doc
                return None
            
            def find(self, query=None):
                if query and 'collaborators' in query:
                    user_id = query['collaborators']
                    return [doc for doc in self.collection.values() if user_id in doc.get('collaborators', [])]
                elif query and 'project_id' in query:
                    project_id = query['project_id']
                    return [doc for doc in self.collection.values() if doc.get('project_id') == project_id]
                return list(self.collection.values())
            
            def update_one(self, query, update):
                doc = self.find_one(query)
                if doc:
                    if '$set' in update:
                        doc.update(update['$set'])
                    elif '$unset' in update:
                        for key in update['$unset']:
                            if key in doc:
                                del doc[key]
                    self.db.save()
                return type('Result', (), {'matched_count': 1 if doc else 0, 'modified_count': 1 if doc else 0})()
            
            def delete_one(self, query):
                doc = self.find_one(query)
                if doc and '_id' in doc:
                    del self.collection[doc['_id']]
                    self.db.save()
                return type('Result', (), {'deleted_count': 1 if doc else 0})()
        
        # Use file-based database
        file_db = FileDB()
        db = type('DB', (), {'__getitem__': lambda self, name: file_db.get_collection(name)})()
        print("✅ File-based storage initialized")

# Register REST API routes
routes = create_routes(db)
app.register_blueprint(routes)

# Store active users per project room
active_users = {}  # {project_id: {user_id: {username, color, cursor_position}}}

# ===== SOCKETIO EVENTS =====

@socketio.on('connect')
def handle_connect():
    print(f'Client connected: {request.sid}')
    emit('connected', {'sid': request.sid})

@socketio.on('disconnect')
def handle_disconnect():
    print(f'Client disconnected: {request.sid}')
    # Remove user from all rooms
    for project_id in list(active_users.keys()):
        for user_id in list(active_users[project_id].keys()):
            if active_users[project_id][user_id].get('sid') == request.sid:
                del active_users[project_id][user_id]
                emit('user_left', {
                    'user_id': user_id,
                    'project_id': project_id
                }, room=project_id)
                
                if not active_users[project_id]:
                    del active_users[project_id]
                break

@socketio.on('join_project')
def handle_join_project(data):
    project_id = data.get('project_id')
    user_id = data.get('user_id')
    username = data.get('username')
    color = data.get('color')
    
    if not all([project_id, user_id, username, color]):
        emit('error', {'message': 'Missing required fields'})
        return
    
    # Join the room
    join_room(project_id)
    
    # Initialize project in active_users if needed
    if project_id not in active_users:
        active_users[project_id] = {}
    
    # Add user to active users
    active_users[project_id][user_id] = {
        'username': username,
        'color': color,
        'cursor_position': None,
        'sid': request.sid
    }
    
    # Notify others that user joined
    emit('user_joined', {
        'user_id': user_id,
        'username': username,
        'color': color,
        'project_id': project_id
    }, room=project_id, skip_sid=request.sid)
    
    # Send current active users to the new user
    emit('active_users', {
        'users': {uid: {
            'username': udata['username'],
            'color': udata['color'],
            'cursor_position': udata['cursor_position']
        } for uid, udata in active_users[project_id].items() if uid != user_id}
    })
    
    print(f'User {username} joined project {project_id}')

@socketio.on('leave_project')
def handle_leave_project(data):
    project_id = data.get('project_id')
    user_id = data.get('user_id')
    
    if not all([project_id, user_id]):
        return
    
    leave_room(project_id)
    
    # Remove user from active users
    if project_id in active_users and user_id in active_users[project_id]:
        del active_users[project_id][user_id]
        
        if not active_users[project_id]:
            del active_users[project_id]
    
    # Notify others that user left
    emit('user_left', {
        'user_id': user_id,
        'project_id': project_id
    }, room=project_id)
    
    print(f'User {user_id} left project {project_id}')

@socketio.on('code_change')
def handle_code_change(data):
    project_id = data.get('project_id')
    user_id = data.get('user_id')
    content = data.get('content')
    is_local = data.get('is_local', True)
    
    if not all([project_id, user_id]):
        return
    
    # Only broadcast the change for real-time collaboration
    # Do NOT persist to database - only push/pull operations should persist
    emit('code_update', {
        'user_id': user_id,
        'content': content,
        'is_local': is_local,
        'project_id': project_id
    }, room=project_id, skip_sid=request.sid)

@socketio.on('cursor_move')
def handle_cursor_move(data):
    project_id = data.get('project_id')
    user_id = data.get('user_id')
    position = data.get('position')  # {line, column}
    
    if not all([project_id, user_id, position]):
        return
    
    # Update cursor position
    if project_id in active_users and user_id in active_users[project_id]:
        active_users[project_id][user_id]['cursor_position'] = position
    
    # Broadcast cursor position to other users
    emit('cursor_update', {
        'user_id': user_id,
        'position': position,
        'project_id': project_id
    }, room=project_id, skip_sid=request.sid)

@socketio.on('version_captured')
def handle_version_captured(data):
    project_id = data.get('project_id')
    version_data = data.get('version')
    
    if not all([project_id, version_data]):
        return
    
    # Broadcast to all users in the project
    emit('new_version', {
        'project_id': project_id,
        'version': version_data
    }, room=project_id)

@socketio.on('global_update')
def handle_global_update(data):
    project_id = data.get('project_id')
    content = data.get('content')
    user_id = data.get('user_id')
    
    if not all([project_id, content]):
        return
    
    # Broadcast global content update to all users
    emit('global_content_updated', {
        'project_id': project_id,
        'content': content,
        'updated_by': user_id
    }, room=project_id, skip_sid=request.sid)

@socketio.on('push_to_global')
def handle_push_to_global(data):
    project_id = data.get('project_id')
    user_id = data.get('user_id')
    
    if not all([project_id, user_id]):
        emit('error', {'message': 'Project ID and User ID required'})
        return
    
    # Import here to avoid circular imports
    from models import ProjectModel
    project_model = ProjectModel(db)
    
    # Get local draft content
    local_content = project_model.get_local_draft(project_id, user_id)
    if local_content is None:
        emit('error', {'message': 'No local draft found'})
        return
    
    # Update global content with local draft
    project_model.update_global_content(project_id, local_content)
    
    # Broadcast to all users in the project
    emit('global_content_updated', {
        'project_id': project_id,
        'content': local_content,
        'updated_by': user_id,
        'source': 'push_from_local'
    }, room=project_id)
    
    print(f'User {user_id} pushed local draft to global in project {project_id}')

@socketio.on('pull_from_global')
def handle_pull_from_global(data):
    project_id = data.get('project_id')
    user_id = data.get('user_id')
    
    if not all([project_id, user_id]):
        emit('error', {'message': 'Project ID and User ID required'})
        return
    
    # Import here to avoid circular imports
    from models import ProjectModel
    project_model = ProjectModel(db)
    
    # Get project to access global content
    project = project_model.get_project(project_id)
    if not project:
        emit('error', {'message': 'Project not found'})
        return
    
    # Update local draft with global content
    global_content = project.get('global_content', '')
    project_model.update_local_draft(project_id, user_id, global_content)
    
    # Send to the requesting user only
    emit('local_content_updated', {
        'project_id': project_id,
        'content': global_content,
        'source': 'pull_from_global'
    })
    
    print(f'User {user_id} pulled global content to local in project {project_id}')

@socketio.on('save_local_draft')
def handle_save_local_draft(data):
    project_id = data.get('project_id')
    user_id = data.get('user_id')
    content = data.get('content')
    
    if not all([project_id, user_id, content is not None]):
        emit('error', {'message': 'Project ID, User ID, and content required'})
        return
    
    # Import here to avoid circular imports
    from models import ProjectModel
    project_model = ProjectModel(db)
    
    # Save to local draft only
    project_model.update_local_draft(project_id, user_id, content)
    
    # Notify the user that local draft was saved
    emit('local_draft_saved', {
        'project_id': project_id,
        'user_id': user_id
    })
    
    print(f'User {user_id} saved local draft in project {project_id}')

@socketio.on('save_global_content')
def handle_save_global_content(data):
    project_id = data.get('project_id')
    user_id = data.get('user_id')
    content = data.get('content')
    
    if not all([project_id, content is not None]):
        emit('error', {'message': 'Project ID and content required'})
        return
    
    # Import here to avoid circular imports
    from models import ProjectModel
    project_model = ProjectModel(db)
    
    # Save to global content only
    project_model.update_global_content(project_id, content)
    
    # Broadcast to all users in the project
    emit('global_content_updated', {
        'project_id': project_id,
        'content': content,
        'updated_by': user_id,
        'source': 'direct_save'
    }, room=project_id)
    
    print(f'User {user_id} saved global content in project {project_id}')

# ===== TERMINAL/CONSOLE EVENTS =====

@socketio.on('terminal_command')
def handle_terminal_command(data):
    project_id = data.get('project_id')
    user_id = data.get('user_id')
    command = data.get('command')
    terminal_id = data.get('terminal_id', 'default')
    
    if not all([project_id, user_id, command]):
        emit('error', {'message': 'Project ID, User ID, and command required'})
        return
    
    # Skip processing if this looks like output/error message, not a command
    if command.startswith('#') or command.startswith('Error:') or command.startswith('Connection Error:'):
        return
    
    try:
        # Import here to avoid circular imports
        from code_executor import CodeExecutor
        from models import FileModel
        
        file_model = FileModel(db)
        
        # Handle special commands
        if command.startswith('run '):
            file_path = command[4:].strip()
            if not file_path:
                emit('terminal_output', {
                    'project_id': project_id,
                    'terminal_id': terminal_id,
                    'output': 'Error: Please specify a file to run (e.g., "run src/main.js")\n',
                    'type': 'error'
                })
                return
            
            # Get file and execute
            file_data = file_model.get_file(project_id, file_path)
            if not file_data:
                emit('terminal_output', {
                    'project_id': project_id,
                    'terminal_id': terminal_id,
                    'output': f'Error: File "{file_path}" not found\n',
                    'type': 'error'
                })
                return
            
            emit('terminal_output', {
                'project_id': project_id,
                'terminal_id': terminal_id,
                'output': f'Running {file_path}...\n',
                'type': 'info'
            })
            
            result = CodeExecutor().execute_code(
                file_data['content'],
                file_data['language'],
                file_path=file_path
            )
            
            if result['success']:
                if result['output']:
                    emit('terminal_output', {
                        'project_id': project_id,
                        'terminal_id': terminal_id,
                        'output': result['output'],
                        'type': 'stdout'
                    })
                emit('terminal_output', {
                    'project_id': project_id,
                    'terminal_id': terminal_id,
                    'output': 'Process finished with exit code 0\n',
                    'type': 'success'
                })
            else:
                if result['error']:
                    emit('terminal_output', {
                        'project_id': project_id,
                        'terminal_id': terminal_id,
                        'output': result['error'],
                        'type': 'stderr'
                    })
                emit('terminal_output', {
                    'project_id': project_id,
                    'terminal_id': terminal_id,
                    'output': f'Process finished with exit code {result.get("return_code", 1)}\n',
                    'type': 'error'
                })
        
        elif command.startswith('exec '):
            # Execute code directly from terminal
            code = command[5:].strip()
            if not code:
                emit('terminal_output', {
                    'project_id': project_id,
                    'terminal_id': terminal_id,
                    'output': 'Error: Please provide code to execute (e.g., "exec console.log(\'hello\')")\n',
                    'type': 'error'
                })
                return
            
            emit('terminal_output', {
                'project_id': project_id,
                'terminal_id': terminal_id,
                'output': 'Executing code...\n',
                'type': 'info'
            })
            
            # Default to JavaScript for exec command
            result = CodeExecutor().execute_code(code, 'javascript')
            
            if result['success']:
                if result['output']:
                    emit('terminal_output', {
                        'project_id': project_id,
                        'terminal_id': terminal_id,
                        'output': result['output'],
                        'type': 'stdout'
                    })
                emit('terminal_output', {
                    'project_id': project_id,
                    'terminal_id': terminal_id,
                    'output': 'Process finished with exit code 0\n',
                    'type': 'success'
                })
            else:
                if result['error']:
                    emit('terminal_output', {
                        'project_id': project_id,
                        'terminal_id': terminal_id,
                        'output': result['error'],
                        'type': 'stderr'
                    })
                emit('terminal_output', {
                    'project_id': project_id,
                    'terminal_id': terminal_id,
                    'output': f'Process finished with exit code {result.get("return_code", 1)}\n',
                    'type': 'error'
                })
        
        elif command.startswith('compile '):
            file_path = command[8:].strip()
            if not file_path:
                emit('terminal_output', {
                    'project_id': project_id,
                    'terminal_id': terminal_id,
                    'output': 'Error: Please specify a file to compile (e.g., "compile src/main.java")\n',
                    'type': 'error'
                })
                return
            
            # Get file and check compilation
            file_data = file_model.get_file(project_id, file_path)
            if not file_data:
                emit('terminal_output', {
                    'project_id': project_id,
                    'terminal_id': terminal_id,
                    'output': f'Error: File "{file_path}" not found\n',
                    'type': 'error'
                })
                return
            
            if file_data['language'] not in ['java', 'cpp', 'c']:
                emit('terminal_output', {
                    'project_id': project_id,
                    'terminal_id': terminal_id,
                    'output': f'Error: File "{file_path}" is not a compiled language\n',
                    'type': 'error'
                })
                return
            
            emit('terminal_output', {
                'project_id': project_id,
                'terminal_id': terminal_id,
                'output': f'Compiling {file_path}...\n',
                'type': 'info'
            })
            
            # Execute compilation only (dry run)
            result = CodeExecutor().execute_code(
                file_data['content'],
                file_data['language'],
                file_path=file_path
            )
            
            if result['success']:
                emit('terminal_output', {
                    'project_id': project_id,
                    'terminal_id': terminal_id,
                    'output': 'Compilation successful\n',
                    'type': 'success'
                })
            else:
                emit('terminal_output', {
                    'project_id': project_id,
                    'terminal_id': terminal_id,
                    'output': f'Compilation failed: {result.get("error", "Unknown error")}\n',
                    'type': 'error'
                })
        
        elif command in ['clear', 'cls']:
            emit('terminal_clear', {
                'project_id': project_id,
                'terminal_id': terminal_id
            })
        
        elif command in ['help', '?']:
            help_text = '''
Available commands:
  run <file>     - Execute a file (e.g., "run src/main.js")
  exec <code>    - Execute code directly (e.g., "exec console.log('hello')")
  compile <file> - Compile a file (e.g., "compile src/main.java")
  clear/cls      - Clear terminal
  help/?         - Show this help message
  ls             - List files in project
  pwd            - Show current directory
'''
            emit('terminal_output', {
                'project_id': project_id,
                'terminal_id': terminal_id,
                'output': help_text,
                'type': 'info'
            })
        
        elif command == 'ls':
            file_tree = file_model.get_file_tree(project_id)
            ls_output = _format_file_tree(file_tree)
            emit('terminal_output', {
                'project_id': project_id,
                'terminal_id': terminal_id,
                'output': ls_output,
                'type': 'stdout'
            })
        
        elif command == 'pwd':
            emit('terminal_output', {
                'project_id': project_id,
                'terminal_id': terminal_id,
                'output': '/project\n',
                'type': 'stdout'
            })
        
        else:
            emit('terminal_output', {
                'project_id': project_id,
                'terminal_id': terminal_id,
                'output': f'Command not recognized: {command}. Type "help" for available commands.\n',
                'type': 'error'
            })
    
    except Exception as e:
        emit('terminal_output', {
            'project_id': project_id,
            'terminal_id': terminal_id,
            'output': f'Terminal error: {str(e)}\n',
            'type': 'error'
        })

def _format_file_tree(tree, indent=0):
    output = []
    prefix = '  ' * indent
    
    if isinstance(tree, dict):
        if tree.get('type') == 'folder':
            output.append(f'{prefix}📁 {tree.get("name", "folder")}/')
            children = tree.get('children', {})
            for name, child in children.items():
                output.extend(_format_file_tree(child, indent + 1))
        elif tree.get('type') == 'file':
            name = tree.get('name', 'file')
            language = tree.get('language', '')
            icon = _get_file_icon(name, language)
            output.append(f'{prefix}{icon} {name}')
    
    return '\n'.join(output)

def _get_file_icon(filename, language):
    ext = filename.split('.')[-1].lower() if '.' in filename else ''
    icons = {
        'js': '🟨',
        'py': '🐍',
        'java': '☕',
        'cpp': '🔧',
        'c': '⚙️',
        'html': '🌐',
        'css': '🎨',
        'json': '📋',
        'md': '📝',
        'txt': '📄'
    }
    return icons.get(ext, '📄')

@app.route('/')
def index():
    return {
        'message': 'Collaborative Code Editor API',
        'version': '1.0.0',
        'endpoints': {
            'users': '/api/users',
            'projects': '/api/projects',
            'versions': '/api/versions',
            'push_to_global': '/api/projects/<project_id>/push-to-global',
            'pull_from_global': '/api/projects/<project_id>/pull-from-global',
            'files': {
                'get_file_tree': '/api/projects/<project_id>/files',
                'create_file': '/api/projects/<project_id>/files',
                'get_file_content': '/api/projects/<project_id>/files/content?path=<file_path>',
                'update_file': '/api/projects/<project_id>/files/content',
                'delete_file': '/api/projects/<project_id>/files?path=<file_path>'
            },
            'execution': {
                'execute_code': '/api/execute',
                'execute_project_file': '/api/projects/<project_id>/execute',
                'get_languages': '/api/languages',
                'stop_execution': '/api/execute/<execution_id>/stop'
            }
        },
        'socket_events': {
            'code_change': 'code_change (real-time only, no persistence)',
            'push_to_global': 'push_to_global (local → global)',
            'pull_from_global': 'pull_from_global (global → local)',
            'save_local_draft': 'save_local_draft (explicit local save)',
            'save_global_content': 'save_global_content (explicit global save)',
            'global_update': 'global_update (direct global update)',
            'terminal_command': 'terminal_command (terminal execution)',
            'file_operations': 'file_create, file_update, file_delete (real-time file sync)'
        },
        'supported_languages': [
            'javascript', 'python', 'java', 'cpp', 'c', 'html', 'css', 'json', 'md'
        ],
        'features': [
            'Multi-file support with virtual file system',
            'Code execution with subprocess',
            'Real-time collaboration',
            'Terminal/Console with commands',
            'Version control',
            'Local/Global content isolation'
        ],
        'note': 'Local and global content are completely isolated. Only push/pull operations transfer data between them.'
    }

if __name__ == '__main__':
    print('Starting Collaborative Code Editor Server...')
    print('Server running on http://localhost:5000')
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)
