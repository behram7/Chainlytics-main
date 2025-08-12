import os
import time
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from langchain_community.agent_toolkits.sql.toolkit import SQLDatabaseToolkit
from langchain_community.utilities.sql_database import SQLDatabase
from langchain_groq import ChatGroq
from langchain.agents import create_sql_agent, AgentExecutor
from langchain.agents.agent_types import AgentType
from langchain.callbacks.base import BaseCallbackHandler
import re

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)

# Initialize LangChain components
groq_api_key = os.getenv("GROQ_API_KEY")
if not groq_api_key:
    raise ValueError("GROQ_API_KEY not found in environment variables")

llm = ChatGroq(
    model="meta-llama/llama-4-scout-17b-16e-instruct",
    api_key=groq_api_key
)

db = SQLDatabase.from_uri("sqlite:///outfitters_products.db")
toolkit = SQLDatabaseToolkit(db=db, llm=llm)

class SQLCaptureCallback(BaseCallbackHandler):
    def __init__(self):
        self.sql_queries = []
    
    def on_tool_start(self, serialized, input_str, **kwargs):
        # Capture SQL queries when they're executed
        if isinstance(input_str, str) and ('SELECT' in input_str.upper() or 'INSERT' in input_str.upper() or 'UPDATE' in input_str.upper() or 'DELETE' in input_str.upper()):
            self.sql_queries.append(input_str.strip())
        elif isinstance(input_str, dict) and 'query' in input_str:
            self.sql_queries.append(input_str['query'].strip())
agent_executor = create_sql_agent(
    llm=llm,
    toolkit=toolkit,
    verbose=True,
    agent_type=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
    return_intermediate_steps=True
)

def format_query_result(result_text):
    """Try to format query result as structured data for better display"""
    try:
        # Check if result contains multiple rows of data
        lines = result_text.strip().split('\n')
        
        # Simple heuristic: if we have multiple lines and they contain common separators
        if len(lines) > 1:
            # Check for common table patterns
            for line in lines:
                if '|' in line and len(line.split('|')) > 2:
                    # Pipe-separated format - convert to proper table data
                    return parse_pipe_table(lines)
                elif '\t' in line:
                    # Tab-separated format
                    return parse_tab_table(lines)
        
        # If no structured format detected, return as-is
        return {'type': 'text', 'data': result_text}
        
    except Exception:
        return {'type': 'text', 'data': result_text}

def parse_pipe_table(lines):
    """Parse pipe-separated table format"""
    clean_lines = [line.strip() for line in lines if line.strip() and not line.strip().startswith('-')]
    
    if len(clean_lines) < 2:
        return {'type': 'text', 'data': '\n'.join(lines)}
    
    # Extract headers and data
    headers = [h.strip() for h in clean_lines[0].split('|') if h.strip()]
    rows = []
    
    for line in clean_lines[1:]:
        row_data = [cell.strip() for cell in line.split('|') if cell.strip()]
        if len(row_data) == len(headers):
            rows.append(row_data)
    
    if rows:
        return {'type': 'table', 'headers': headers, 'rows': rows}
    else:
        return {'type': 'text', 'data': '\n'.join(lines)}

def parse_tab_table(lines):
    """Parse tab-separated table format"""
    clean_lines = [line.strip() for line in lines if line.strip()]
    
    if len(clean_lines) < 2:
        return {'type': 'text', 'data': '\n'.join(lines)}
    
    headers = clean_lines[0].split('\t')
    rows = []
    
    for line in clean_lines[1:]:
        row_data = line.split('\t')
        if len(row_data) == len(headers):
            rows.append(row_data)
    
    if rows:
        return {'type': 'table', 'headers': headers, 'rows': rows}
    else:
        return {'type': 'text', 'data': '\n'.join(lines)}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/query', methods=['POST'])
def process_query():
    try:
        data = request.get_json()
        user_query = data.get('query', '')
        
        if not user_query:
            return jsonify({'error': 'Query is required'}), 400
        
        start_time = time.time()
        
        # Create callback to capture SQL queries
        sql_callback = SQLCaptureCallback()
        
        # Process query with LangChain agent
        result = agent_executor.invoke({"input": user_query}, {"callbacks": [sql_callback]})
        
        execution_time = round((time.time() - start_time) * 1000, 2)  # Convert to milliseconds
        
        # Get the captured SQL query
        sql_query = "No SQL query found"
        if sql_callback.sql_queries:
            sql_query = sql_callback.sql_queries[-1]  # Get the last (most relevant) SQL query
        else:
            # Fallback: Extract from intermediate steps
            if 'intermediate_steps' in result and result['intermediate_steps']:
                for step in result['intermediate_steps']:
                    if len(step) >= 2:
                        action, observation = step
                        # Check if this is a SQL tool action
                        if hasattr(action, 'tool') and 'sql' in action.tool.lower():
                            if hasattr(action, 'tool_input'):
                                # Extract the actual SQL query from tool input
                                tool_input = action.tool_input
                                if isinstance(tool_input, dict) and 'query' in tool_input:
                                    sql_query = tool_input['query']
                                    break
                                elif isinstance(tool_input, str):
                                    sql_query = tool_input
                                    break
        
        # Try to format the result as structured data if it looks like a table
        formatted_result = format_query_result(result['output'])
        
        return jsonify({
            'result': result['output'],
            'formatted_result': formatted_result,
            'sql_query': sql_query,
            'execution_time': execution_time,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/database/status')
def get_db_status():
    try:
        # Get database info
        conn = sqlite3.connect('outfitters_products.db')
        cursor = conn.cursor()
        
        # Get table info
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        # Get record count from main table (assuming products table exists)
        try:
            cursor.execute("SELECT COUNT(*) FROM products;")
            record_count = cursor.fetchone()[0]
        except:
            # Fallback - get count from any table
            if tables:
                table_name = tables[0][0]
                cursor.execute(f"SELECT COUNT(*) FROM {table_name};")
                record_count = cursor.fetchone()[0]
            else:
                record_count = 0
        
        # Get file modification time
        import os
        db_file_path = 'outfitters_products.db'
        if os.path.exists(db_file_path):
            last_modified = datetime.fromtimestamp(os.path.getmtime(db_file_path)).isoformat()
        else:
            last_modified = "Unknown"
        
        conn.close()
        
        return jsonify({
            'database_name': 'outfitters_products.db',
            'status': 'Connected',
            'record_count': record_count,
            'table_count': len(tables),
            'last_updated': last_modified
        })
        
    except Exception as e:
        return jsonify({
            'database_name': 'outfitters_products.db',
            'status': 'Error',
            'error': str(e)
        }), 500

@app.route('/api/database/schema')
def get_db_schema():
    try:
        conn = sqlite3.connect('outfitters_products.db')
        cursor = conn.cursor()
        
        # Get all tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        schema_info = []
        
        for table in tables:
            table_name = table[0]
            
            # Get column info
            cursor.execute(f"PRAGMA table_info({table_name});")
            columns = cursor.fetchall()
            
            # Get sample data (first 3 rows)
            cursor.execute(f"SELECT * FROM {table_name} LIMIT 3;")
            sample_data = cursor.fetchall()
            
            schema_info.append({
                'table_name': table_name,
                'columns': [{'name': col[1], 'type': col[2], 'nullable': not col[3]} for col in columns],
                'sample_data': sample_data
            })
        
        conn.close()
        
        return jsonify({'schema': schema_info})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)