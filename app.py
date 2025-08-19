from flask import Flask, request, jsonify
import tempfile
import os
import subprocess
import json
import sys
import traceback
from pathlib import Path

app = Flask(__name__)

def validate_script(script):
    if not script or not isinstance(script, str):
        raise ValueError("Script must be a non-empty string")
    
    if "def main(" not in script and "def main()" not in script:
        raise ValueError("Script must contain a main() function")
    
    return True

def execute_python_script(script):
    
    with tempfile.TemporaryDirectory() as tmpdir:
        script_path = os.path.join(tmpdir, "user_script.py")
        wrapper_path = os.path.join(tmpdir, "wrapper.py")
        
        with open(script_path, 'w') as f:
            f.write(script)
        
        wrapper_code = '''
import sys
import json
import io
from contextlib import redirect_stdout

sys.path.insert(0, '/tmp')
import user_script

stdout_capture = io.StringIO()

try:
    with redirect_stdout(stdout_capture):
        result = user_script.main()
    
    json_result = json.dumps(result)
    
    output = {
        "success": True,
        "result": result,
        "stdout": stdout_capture.getvalue()
    }
except Exception as e:
    output = {
        "success": False,
        "error": str(e),
        "stdout": stdout_capture.getvalue()
    }

print(json.dumps(output))
'''
        
        with open(wrapper_path, 'w') as f:
            f.write(wrapper_code)
        
        nsjail_cmd = [
            'nsjail',
            '-Mo',
            '--chroot', '/',
            '--user', '1000',
            '--group', '1000',
            '--time_limit', '5',
            '--max_cpus', '1',
            '--rlimit_as', '512',
            '--rlimit_cpu', '5',
            '--rlimit_fsize', '10',
            '--rlimit_nofile', '50',
            '--disable_proc',
            '--quiet',
            '-R', '/usr',
            '-R', '/lib',
            '-R', '/lib64',
            '-R', '/bin',
            '-R', '/sbin',
            '-T', '/dev',
            '-T', '/proc',
            '-T', '/sys',
            '-B', f'{script_path}:/tmp/user_script.py',
            '-B', f'{wrapper_path}:/tmp/wrapper.py',
            '--',
            '/usr/bin/python3', '/tmp/wrapper.py'
        ]
        
        try:
            result = subprocess.run(
                nsjail_cmd,
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode != 0:
                if result.stderr:
                    raise RuntimeError(f"Sandbox execution failed: {result.stderr}")
                
            if result.stdout:
                try:
                    output_data = json.loads(result.stdout)
                    if output_data.get('success'):
                        return {
                            'result': output_data.get('result'),
                            'stdout': output_data.get('stdout', '')
                        }
                    else:
                        raise RuntimeError(f"Script execution failed: {output_data.get('error', 'Unknown error')}")
                except json.JSONDecodeError:
                    raise RuntimeError(f"Failed to parse script output: {result.stdout}")
            else:
                raise RuntimeError("Script produced no output")
                
        except subprocess.TimeoutExpired:
            raise RuntimeError("Script execution timed out (10 seconds limit)")
        except FileNotFoundError:
            print("WARNING: nsjail not found, running without sandbox (UNSAFE!)", file=sys.stderr)
            return execute_python_unsafe(script_path, wrapper_path)

def execute_python_unsafe(script_path, wrapper_path):
    try:
        result = subprocess.run(
            [sys.executable, wrapper_path],
            capture_output=True,
            text=True,
            timeout=5,
            cwd=os.path.dirname(script_path)
        )
        
        if result.stdout:
            output_data = json.loads(result.stdout)
            if output_data.get('success'):
                return {
                    'result': output_data.get('result'),
                    'stdout': output_data.get('stdout', '')
                }
            else:
                raise RuntimeError(f"Script execution failed: {output_data.get('error', 'Unknown error')}")
        else:
            raise RuntimeError("Script produced no output")
            
    except subprocess.TimeoutExpired:
        raise RuntimeError("Script execution timed out")
    except json.JSONDecodeError:
        raise RuntimeError(f"Failed to parse script output: {result.stdout}")

@app.route('/execute', methods=['POST'])
def execute():
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No JSON data provided'}), 400
        
        script = data.get('script', '')
        
        try:
            validate_script(script)
        except ValueError as e:
            return jsonify({'error': str(e)}), 400
        
        result = execute_python_script(script)
        
        return jsonify(result), 200
        
    except RuntimeError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        print(f"Unexpected error: {traceback.format_exc()}", file=sys.stderr)
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy'}), 200

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port, debug=False)