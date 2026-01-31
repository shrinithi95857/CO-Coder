# Collaborative Code Editor SaaS

A real-time collaborative code editor built with React, Flask, MongoDB, and WebSockets. Multiple users can edit code simultaneously with unique cursor colors, capture versions, and manage local/global changes.

## 🚀 Features

### ✨ Real-Time Collaboration
- **Multi-user editing**: Multiple users can edit the same code file simultaneously
- **Cursor tracking**: See other users' cursors with unique colors and labels
- **Live updates**: Changes are instantly synchronized across all users
- **Active user list**: View all collaborators currently editing

### 📸 Version Control
- **Capture versions**: Save snapshots of your code with optional messages
- **Version history**: Browse all past captures with timestamps and authors
- **Restore versions**: Revert to any previous version with one click
- **Global updates**: Captured versions become the new global state

### ⌨️ Integrated Terminal
- **Run code**: Execute code directly from the editor
- **Commands**: Type commands like `help`, `ls`, `run <file>`, `exec <code>`
- **Output**: See execution results in the terminal panel

### 💻 Local & Global Modes
- **Local mode**: Work on your own draft without affecting others
- **Global mode**: Edit the shared global version visible to all
- **Pull global**: Sync your local draft with the latest global version
- **Unsaved indicator**: Visual badge when local changes differ from global

### 📁 Project Explorer
- **File tree**: Browse project files and folders
- **Main document**: Edit the primary document
- **Multi-file support**: Switch between files in the project structure

### 🎨 Code Editor Features
- **Monaco Editor**: Powerful code editor with IntelliSense
- **Syntax highlighting**: Support for 16+ programming languages
- **Language switching**: Change syntax highlighting on the fly
- **Dark theme**: Professional dark theme
- **Minimap**: Quick code navigation

### 🎨 Supported Languages
JavaScript, TypeScript, Python, Java, C++, C, C#, Go, Rust, Ruby, PHP, HTML, CSS, JSON, SQL, Markdown

## 🏗️ Tech Stack

### Backend
- **Flask**: Web framework
- **Flask-SocketIO**: WebSocket support for real-time communication
- **MongoDB**: NoSQL database for storing projects, users, and versions
- **PyMongo**: MongoDB driver for Python

### Frontend
- **React**: UI library
- **Monaco Editor**: Code editor component
- **Socket.IO Client**: WebSocket client
- **Axios**: HTTP client for REST API calls

## 📋 Prerequisites

- **Python 3.8+**
- **Node.js 16+** and npm
- **MongoDB 5.0+** (running locally or remote)

## 🔧 Installation

### 1. Clone or Navigate to Project
```bash
cd collaborative-editor
```

### 2. Backend Setup

#### Install Python dependencies
```bash
cd backend
pip install -r requirements.txt
```

#### Configure MongoDB (Optional)
Edit `backend/config.py` to change MongoDB connection string:
```python
MONGO_URI = 'mongodb://localhost:27017/collaborative_editor'
```

### 3. Frontend Setup

#### Install Node dependencies
```bash
cd ../frontend
npm install
```

## 🚀 Running the Application

### 1. Start MongoDB
Make sure MongoDB is running on your system:

**Windows:**
```bash
net start MongoDB
```

**macOS/Linux:**
```bash
sudo systemctl start mongod
# or
mongod
```

### 2. Start Backend Server
```bash
cd backend
python app.py
```
Backend will run on **http://localhost:5000**

### 3. Start Frontend Development Server
Open a new terminal:
```bash
cd frontend
npm start
```
Frontend will run on **http://localhost:3000**

### 4. Access the Application
Open your browser and navigate to:
```
http://localhost:3000
```

## 👥 Usage Guide

### Getting Started
1. **Enter username**: When you open the app, enter your username
2. **Unique color**: You'll be assigned a unique color for your cursor
3. **Start coding**: Begin editing in the Monaco editor

### Working with Modes

#### Global Mode (🌐)
- Default mode when you join
- Changes are immediately visible to all users
- Your edits are auto-saved to the server
- Real-time synchronization with all collaborators

#### Local Mode (💻)
- Switch to work on your personal draft
- Changes are saved locally and not shared
- "Unsaved local changes" badge appears when you have modifications
- Use "Pull Global" to sync with the latest global version

### Capturing Versions
1. Click the **📸 Capture** button in the toolbar
2. (Optional) Add a message describing the version
3. Click **Capture** to save
4. Your current code becomes the new global version
5. All users are notified of the new version

### Restoring Versions
1. Browse the **Version History** sidebar
2. Find the version you want to restore
3. Click the **Restore** button
4. Confirm the restoration
5. The selected version becomes the current global code

### Changing Languages
1. Use the language dropdown in the toolbar
2. Select your desired programming language
3. Syntax highlighting updates immediately

## 📁 Project Structure

```
collaborative-editor/
├── backend/
│   ├── app.py              # Main Flask app with SocketIO
│   ├── models.py           # MongoDB data models
│   ├── routes.py           # REST API endpoints
│   ├── config.py           # Configuration settings
│   └── requirements.txt    # Python dependencies
├── frontend/
│   ├── public/
│   │   └── index.html      # HTML template
│   ├── src/
│   │   ├── components/
│   │   │   ├── Editor.jsx          # Code editor wrapper
│   │   │   ├── FileExplorer.jsx    # Project file tree
│   │   │   ├── Terminal.jsx        # Integrated terminal
│   │   │   ├── Toolbar.jsx         # Top toolbar
│   │   │   ├── UserList.jsx        # Active users
│   │   │   └── VersionHistory.jsx  # Version history
│   │   ├── App.jsx         # Main app component
│   │   ├── App.css         # Application styles
│   │   └── index.jsx       # React entry point
│   └── package.json        # Node dependencies
└── README.md              # This file
```

## 🔌 API Endpoints

### User Routes
- `POST /api/users` - Create or get user
- `GET /api/users/<user_id>` - Get user by ID
- `GET /api/users/username/<username>` - Get user by username

### Project Routes
- `POST /api/projects` - Create new project
- `GET /api/projects` - Get all projects
- `GET /api/projects/<project_id>` - Get specific project
- `PUT /api/projects/<project_id>/global` - Update global content
- `PUT /api/projects/<project_id>/local/<user_id>` - Update local draft
- `GET /api/projects/<project_id>/local/<user_id>` - Get local draft
- `DELETE /api/projects/<project_id>/local/<user_id>` - Clear local draft
- `PUT /api/projects/<project_id>/language` - Update language

### Version Routes
- `POST /api/versions` - Create new version
- `GET /api/versions/project/<project_id>` - Get project versions
- `GET /api/versions/<version_id>` - Get specific version
- `DELETE /api/versions/<version_id>` - Delete version

## 🔥 WebSocket Events

### Client → Server
- `join_project` - Join a project room
- `leave_project` - Leave a project room
- `code_change` - Broadcast code changes
- `cursor_move` - Update cursor position
- `version_captured` - Notify new version created
- `global_update` - Broadcast global content update

### Server → Client
- `connected` - Connection established
- `active_users` - List of current users
- `user_joined` - New user joined
- `user_left` - User disconnected
- `code_update` - Code changed by another user
- `cursor_update` - Cursor position updated
- `global_content_updated` - Global content changed
- `new_version` - New version captured

## 🎯 Key Features Explained

### Cursor Synchronization
- Each user gets a unique color from a predefined palette
- Cursor positions are tracked in real-time
- Labels show username above cursor position
- Monaco editor decorations render remote cursors

### Auto-Save
- Changes are debounced (1 second delay)
- Prevents excessive database writes
- Works in both local and global modes
- No manual save button needed

### Version Management
- Versions include content, timestamp, author, and optional message
- Stored separately from project documents
- Can be restored to become the new global version
- History is sorted by timestamp (newest first)

## 🛠️ Troubleshooting

### MongoDB Connection Issues
- Ensure MongoDB is running: `mongod --version`
- Check connection string in `backend/config.py`
- Verify MongoDB is accessible on port 27017

### Port Already in Use
- Backend (5000): Change port in `backend/app.py`
- Frontend (3000): Set `PORT=3001` environment variable

### WebSocket Connection Failed
- Ensure backend is running before starting frontend
- Check CORS settings in `backend/app.py`
- Verify SOCKET_URL in `frontend/src/App.jsx`

### Editor Not Loading
- Check browser console for errors
- Ensure Monaco Editor package is installed
- Clear browser cache and reload

## 🚀 Production Deployment

### Backend
1. Set production environment variables
2. Use a production WSGI server (gunicorn)
3. Configure MongoDB connection string
4. Enable HTTPS and update CORS settings

### Frontend
1. Build production bundle: `npm run build`
2. Serve static files with nginx or Apache
3. Update API_URL and SOCKET_URL to production URLs

### Database
1. Use MongoDB Atlas or managed MongoDB service
2. Enable authentication and access control
3. Set up regular backups
4. Configure connection pooling

## 📝 Future Enhancements

- [ ] User authentication and authorization
- [ ] Multiple projects per user
- [ ] Code commenting and annotations
- [ ] File upload/download
- [ ] Diff view for versions
- [ ] Chat functionality
- [ ] Code execution (sandbox)
- [ ] Collaborative debugging
- [ ] Project templates

## 🤝 Contributing

Feel free to fork this project and submit pull requests for improvements!

## 📄 License

This project is open-source and available for educational purposes.

## 👨‍💻 Author

Built as a SaaS demonstration project showcasing real-time collaboration features.

---

**Happy Collaborative Coding! 🎉**
