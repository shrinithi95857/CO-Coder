import subprocess
import tempfile
import os
import json
import time
import threading
import uuid
from datetime import datetime
import signal

class CodeExecutor:
    def __init__(self):
        self.active_processes = {}
        print("✅ CodeExecutor initialized with subprocess execution")
    
    def execute_code(self, code, language, file_path=None, input_data=None, timeout=30):
        execution_id = str(uuid.uuid4())
        
        try:
            if language == 'javascript':
                return self._execute_javascript(code, file_path, input_data, timeout)
            elif language == 'python':
                return self._execute_python(code, file_path, input_data, timeout)
            elif language == 'java':
                return self._execute_java(code, file_path, input_data, timeout)
            elif language == 'cpp':
                return self._execute_cpp(code, file_path, input_data, timeout)
            elif language == 'c':
                return self._execute_c(code, file_path, input_data, timeout)
            elif language == 'html':
                return self._execute_html(code, file_path)
            else:
                return {
                    'success': False,
                    'error': f'Language {language} not supported',
                    'execution_id': execution_id
                }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'execution_id': execution_id
            }
    
    def _execute_javascript(self, code, file_path=None, input_data=None, timeout=30):
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
                f.write(code)
                temp_file = f.name
            
            try:
                process = subprocess.run(
                    ['node', temp_file],
                    input=input_data or '',
                    text=True,
                    capture_output=True,
                    timeout=timeout
                )
                
                return {
                    'success': process.returncode == 0,
                    'output': process.stdout,
                    'error': process.stderr,
                    'return_code': process.returncode
                }
            finally:
                os.unlink(temp_file)
        except FileNotFoundError:
            return {
                'success': False,
                'error': 'Node.js is not installed. Please install Node.js to run JavaScript code.',
                'return_code': -1
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _execute_python(self, code, file_path=None, input_data=None, timeout=30):
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                f.write(code)
                temp_file = f.name
            
            try:
                process = subprocess.run(
                    ['python', temp_file],
                    input=input_data or '',
                    text=True,
                    capture_output=True,
                    timeout=timeout
                )
                
                return {
                    'success': process.returncode == 0,
                    'output': process.stdout,
                    'error': process.stderr,
                    'return_code': process.returncode
                }
            finally:
                os.unlink(temp_file)
        except FileNotFoundError:
            return {
                'success': False,
                'error': 'Python is not installed. Please install Python to run Python code.',
                'return_code': -1
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _execute_java(self, code, file_path=None, input_data=None, timeout=30):
        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                # Extract class name from code
                class_name = self._extract_java_class_name(code)
                if not class_name:
                    return {'success': False, 'error': 'No public class found in Java code'}
                
                java_file = os.path.join(temp_dir, f'{class_name}.java')
                with open(java_file, 'w') as f:
                    f.write(code)
                
                # Compile
                try:
                    compile_process = subprocess.run(
                        ['javac', java_file],
                        capture_output=True,
                        text=True,
                        timeout=timeout
                    )
                except FileNotFoundError:
                    return {
                        'success': False,
                        'error': 'Java compiler (javac) is not installed. Please install JDK to compile Java code.',
                        'return_code': -1
                    }
                
                if compile_process.returncode != 0:
                    return {
                        'success': False,
                        'error': f'Compilation error: {compile_process.stderr}',
                        'return_code': compile_process.returncode
                    }
                
                # Run
                try:
                    run_process = subprocess.run(
                        ['java', '-cp', temp_dir, class_name],
                        input=input_data or '',
                        text=True,
                        capture_output=True,
                        timeout=timeout
                    )
                except FileNotFoundError:
                    return {
                        'success': False,
                        'error': 'Java runtime (java) is not installed. Please install JRE to run Java code.',
                        'return_code': -1
                    }
                
                return {
                    'success': run_process.returncode == 0,
                    'output': run_process.stdout,
                    'error': run_process.stderr,
                    'return_code': run_process.returncode
                }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _execute_cpp(self, code, file_path=None, input_data=None, timeout=30):
        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                cpp_file = os.path.join(temp_dir, 'main.cpp')
                exe_file = os.path.join(temp_dir, 'main')
                
                with open(cpp_file, 'w') as f:
                    f.write(code)
                
                # Compile
                try:
                    compile_process = subprocess.run(
                        ['g++', cpp_file, '-o', exe_file],
                        capture_output=True,
                        text=True,
                        timeout=timeout
                    )
                except FileNotFoundError:
                    return {
                        'success': False,
                        'error': 'C++ compiler (g++) is not installed. Please install g++ to compile C++ code.',
                        'return_code': -1
                    }
                
                if compile_process.returncode != 0:
                    return {
                        'success': False,
                        'error': f'Compilation error: {compile_process.stderr}',
                        'return_code': compile_process.returncode
                    }
                
                # Run
                run_process = subprocess.run(
                    [exe_file],
                    input=input_data or '',
                    text=True,
                    capture_output=True,
                    timeout=timeout
                )
                
                return {
                    'success': run_process.returncode == 0,
                    'output': run_process.stdout,
                    'error': run_process.stderr,
                    'return_code': run_process.returncode
                }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _execute_c(self, code, file_path=None, input_data=None, timeout=30):
        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                c_file = os.path.join(temp_dir, 'main.c')
                exe_file = os.path.join(temp_dir, 'main')
                
                with open(c_file, 'w') as f:
                    f.write(code)
                
                # Compile
                try:
                    compile_process = subprocess.run(
                        ['gcc', c_file, '-o', exe_file],
                        capture_output=True,
                        text=True,
                        timeout=timeout
                    )
                except FileNotFoundError:
                    return {
                        'success': False,
                        'error': 'C compiler (gcc) is not installed. Please install gcc to compile C code.',
                        'return_code': -1
                    }
                
                if compile_process.returncode != 0:
                    return {
                        'success': False,
                        'error': f'Compilation error: {compile_process.stderr}',
                        'return_code': compile_process.returncode
                    }
                
                # Run
                run_process = subprocess.run(
                    [exe_file],
                    input=input_data or '',
                    text=True,
                    capture_output=True,
                    timeout=timeout
                )
                
                return {
                    'success': run_process.returncode == 0,
                    'output': run_process.stdout,
                    'error': run_process.stderr,
                    'return_code': run_process.returncode
                }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _execute_html(self, code, file_path=None):
        return {
            'success': True,
            'output': code,
            'error': None,
            'return_code': 0,
            'type': 'html'
        }
    
    def _extract_java_class_name(self, code):
        import re
        match = re.search(r'public\s+class\s+(\w+)', code)
        return match.group(1) if match else None
    
    def stop_execution(self, execution_id):
        if execution_id in self.active_processes:
            process = self.active_processes[execution_id]
            try:
                process.terminate()
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
            except:
                pass
            del self.active_processes[execution_id]
            return True
        return False
    
    def get_supported_languages(self):
        return {
            'javascript': {
                'name': 'JavaScript',
                'extensions': ['js'],
                'compiled': False,
                'requirements': 'Node.js runtime'
            },
            'python': {
                'name': 'Python',
                'extensions': ['py'],
                'compiled': False,
                'requirements': 'Python interpreter'
            },
            'java': {
                'name': 'Java',
                'extensions': ['java'],
                'compiled': True,
                'requirements': 'Java Development Kit (JDK)'
            },
            'cpp': {
                'name': 'C++',
                'extensions': ['cpp', 'cc', 'cxx'],
                'compiled': True,
                'requirements': 'GNU C++ Compiler (g++)'
            },
            'c': {
                'name': 'C',
                'extensions': ['c'],
                'compiled': True,
                'requirements': 'GNU C Compiler (gcc)'
            },
            'html': {
                'name': 'HTML',
                'extensions': ['html', 'htm'],
                'compiled': False,
                'requirements': 'Web browser'
            }
        }
