from flask import Blueprint, request, jsonify
from models import UserModel, ProjectModel, VersionModel, FileModel
from bson.json_util import dumps
from code_executor import CodeExecutor
import json

def create_routes(db):
    routes = Blueprint('routes', __name__)
    
    user_model = UserModel(db)
    project_model = ProjectModel(db)
    version_model = VersionModel(db)
    file_model = FileModel(db)
    code_executor = CodeExecutor()
    
    # ===== USER ROUTES =====
    @routes.route('/api/users', methods=['POST'])
    def create_user():
        data = request.json
        username = data.get('username')
        email = data.get('email')
        
        if not username:
            return jsonify({'error': 'Username required'}), 400
        
        user = user_model.get_or_create_user(username)
        return jsonify(user), 201
    
    @routes.route('/api/users/<user_id>', methods=['GET'])
    def get_user(user_id):
        user = user_model.get_user(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        return jsonify(user)
    
    @routes.route('/api/users/username/<username>', methods=['GET'])
    def get_user_by_username(username):
        user = user_model.get_user_by_username(username)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        return jsonify(user)
    
    # ===== PROJECT ROUTES =====
    @routes.route('/api/projects', methods=['POST'])
    def create_project():
        data = request.json
        name = data.get('name')
        owner_id = data.get('owner_id')
        language = data.get('language', 'javascript')
        
        if not name or not owner_id:
            return jsonify({'error': 'Name and owner_id required'}), 400
        
        project = project_model.create_project(name, owner_id, language)
        return jsonify(project), 201
    
    @routes.route('/api/projects', methods=['GET'])
    def get_projects():
        projects = project_model.get_all_projects()
        return jsonify(projects)
    
    @routes.route('/api/projects/<project_id>', methods=['GET'])
    def get_project(project_id):
        project = project_model.get_project(project_id)
        if not project:
            return jsonify({'error': 'Project not found'}), 404
        return jsonify(project)
    
    @routes.route('/api/projects/user/<user_id>', methods=['GET'])
    def get_user_projects(user_id):
        projects = project_model.get_user_projects(user_id)
        return jsonify(projects)
    
    @routes.route('/api/projects/<project_id>/global', methods=['PUT'])
    def update_global_content(project_id):
        data = request.json
        content = data.get('content')
        
        if content is None:
            return jsonify({'error': 'Content required'}), 400
        
        project_model.update_global_content(project_id, content)
        return jsonify({'message': 'Global content updated'})
    
    @routes.route('/api/projects/<project_id>/local/<user_id>', methods=['PUT'])
    def update_local_draft(project_id, user_id):
        data = request.json
        content = data.get('content')
        
        if content is None:
            return jsonify({'error': 'Content required'}), 400
        
        project_model.update_local_draft(project_id, user_id, content)
        return jsonify({'message': 'Local draft updated'})
    
    @routes.route('/api/projects/<project_id>/local/<user_id>', methods=['GET'])
    def get_local_draft(project_id, user_id):
        content = project_model.get_local_draft(project_id, user_id)
        return jsonify({'content': content})
    
    @routes.route('/api/projects/<project_id>/local/<user_id>', methods=['DELETE'])
    def clear_local_draft(project_id, user_id):
        project_model.clear_local_draft(project_id, user_id)
        return jsonify({'message': 'Local draft cleared'})
    
    @routes.route('/api/projects/<project_id>/push-to-global', methods=['POST'])
    def push_local_to_global(project_id):
        data = request.json
        user_id = data.get('user_id')
        
        if not user_id:
            return jsonify({'error': 'User ID required'}), 400
        
        # Get local draft content
        local_content = project_model.get_local_draft(project_id, user_id)
        if local_content is None:
            return jsonify({'error': 'No local draft found'}), 404
        
        # Update global content with local draft
        project_model.update_global_content(project_id, local_content)
        return jsonify({'message': 'Local draft pushed to global successfully'})
    
    @routes.route('/api/projects/<project_id>/pull-from-global', methods=['POST'])
    def pull_global_to_local(project_id):
        data = request.json
        user_id = data.get('user_id')
        
        if not user_id:
            return jsonify({'error': 'User ID required'}), 400
        
        # Get project to access global content
        project = project_model.get_project(project_id)
        if not project:
            return jsonify({'error': 'Project not found'}), 404
        
        # Update local draft with global content
        global_content = project.get('global_content', '')
        project_model.update_local_draft(project_id, user_id, global_content)
        return jsonify({'message': 'Global content pulled to local successfully'})
    
    @routes.route('/api/projects/<project_id>/language', methods=['PUT'])
    def update_language(project_id):
        data = request.json
        language = data.get('language')
        
        if not language:
            return jsonify({'error': 'Language required'}), 400
        
        project_model.update_language(project_id, language)
        return jsonify({'message': 'Language updated'})
    
    # ===== VERSION ROUTES =====
    @routes.route('/api/versions', methods=['POST'])
    def create_version():
        data = request.json
        project_id = data.get('project_id')
        content = data.get('content')
        captured_by = data.get('captured_by')
        message = data.get('message', '')
        
        if not project_id or content is None or not captured_by:
            return jsonify({'error': 'project_id, content, and captured_by required'}), 400
        
        version = version_model.create_version(project_id, content, captured_by, message)
        return jsonify(version), 201
    
    @routes.route('/api/versions/project/<project_id>', methods=['GET'])
    def get_project_versions(project_id):
        versions = version_model.get_project_versions(project_id)
        return jsonify(versions)
    
    @routes.route('/api/versions/<version_id>', methods=['GET'])
    def get_version(version_id):
        version = version_model.get_version(version_id)
        if not version:
            return jsonify({'error': 'Version not found'}), 404
        return jsonify(version)
    
    @routes.route('/api/versions/<version_id>', methods=['DELETE'])
    def delete_version(version_id):
        version_model.delete_version(version_id)
        return jsonify({'message': 'Version deleted'})
    
    # ===== FILE MANAGEMENT ROUTES =====
    
    @routes.route('/api/projects/<project_id>/files', methods=['GET'])
    def get_file_tree(project_id):
        file_tree = file_model.get_file_tree(project_id)
        return jsonify(file_tree)
    
    @routes.route('/api/projects/<project_id>/files', methods=['POST'])
    def create_file(project_id):
        data = request.json
        path = data.get('path', '')
        name = data.get('name')
        content = data.get('content', '')
        language = data.get('language', 'javascript')
        file_type = data.get('type', 'file')
        
        if not name:
            return jsonify({'error': 'File name required'}), 400
        
        if file_type == 'file':
            result = file_model.create_file(project_id, path, name, content, language)
        else:
            result = file_model.create_folder(project_id, path, name)
        
        if result:
            return jsonify(result), 201
        else:
            return jsonify({'error': 'Failed to create file/folder'}), 500
    
    @routes.route('/api/projects/<project_id>/files/content', methods=['GET'])
    def get_file_content(project_id):
        file_path = request.args.get('path')
        if not file_path:
            return jsonify({'error': 'File path required'}), 400
        
        file_data = file_model.get_file(project_id, file_path)
        if file_data:
            return jsonify(file_data)
        else:
            return jsonify({'error': 'File not found'}), 404
    
    @routes.route('/api/projects/<project_id>/files/content', methods=['PUT'])
    def update_file_content(project_id):
        data = request.json
        file_path = data.get('path')
        content = data.get('content')
        
        if not file_path or content is None:
            return jsonify({'error': 'File path and content required'}), 400
        
        success = file_model.update_file(project_id, file_path, content)
        if success:
            return jsonify({'message': 'File updated successfully'})
        else:
            return jsonify({'error': 'Failed to update file'}), 500
    
    @routes.route('/api/projects/<project_id>/files', methods=['DELETE'])
    def delete_file(project_id):
        file_path = request.args.get('path')
        if not file_path:
            return jsonify({'error': 'File path required'}), 400
        
        success = file_model.delete_file_or_folder(project_id, file_path)
        if success:
            return jsonify({'message': 'File/folder deleted successfully'})
        else:
            return jsonify({'error': 'Failed to delete file/folder'}), 500
    
    # ===== CODE EXECUTION ROUTES =====
    
    @routes.route('/api/execute', methods=['POST'])
    def execute_code():
        data = request.json
        code = data.get('code')
        language = data.get('language')
        input_data = data.get('input', '')
        timeout = data.get('timeout', 30)
        
        if not code or not language:
            return jsonify({'error': 'Code and language required'}), 400
        
        result = code_executor.execute_code(code, language, input_data=input_data, timeout=timeout)
        return jsonify(result)
    
    @routes.route('/api/projects/<project_id>/execute', methods=['POST'])
    def execute_project_file(project_id):
        data = request.json
        file_path = data.get('file_path')
        input_data = data.get('input', '')
        timeout = data.get('timeout', 30)
        
        if not file_path:
            return jsonify({'error': 'File path required'}), 400
        
        # Get file content
        file_data = file_model.get_file(project_id, file_path)
        if not file_data:
            return jsonify({'error': 'File not found'}), 404
        
        # Execute the code
        result = code_executor.execute_code(
            file_data['content'], 
            file_data['language'], 
            file_path=file_path,
            input_data=input_data, 
            timeout=timeout
        )
        return jsonify(result)
    
    @routes.route('/api/languages', methods=['GET'])
    def get_supported_languages():
        return jsonify(code_executor.get_supported_languages())
    
    @routes.route('/api/execute/<execution_id>/stop', methods=['POST'])
    def stop_execution(execution_id):
        success = code_executor.stop_execution(execution_id)
        if success:
            return jsonify({'message': 'Execution stopped'})
        else:
            return jsonify({'error': 'Execution not found'}), 404
    
    return routes
