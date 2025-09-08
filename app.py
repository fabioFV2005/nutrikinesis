from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import base64
import cv2
import numpy as np
from mediapipe_processor import MediaPipeProcessor
import sqlite3
from datetime import datetime
import os

app = Flask(__name__)
CORS(app)

# Initialize MediaPipe processor
mp_processor = MediaPipeProcessor()

# Database setup
def init_db():
    try:
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS workouts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                exercise_type TEXT NOT NULL,
                repetitions INTEGER DEFAULT 0,
                duration INTEGER DEFAULT 0,
                quality_score REAL DEFAULT 0.0,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                start_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                end_time DATETIME,
                total_exercises INTEGER DEFAULT 0,
                total_reps INTEGER DEFAULT 0,
                avg_quality REAL DEFAULT 0.0
            )
        ''')
        
        conn.commit()
        conn.close()
        print("Base de datos inicializada correctamente")
        return True
    except Exception as e:
        print(f"Error inicializando BD: {e}")
        return False

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/workout')
def workout():
    return render_template('workout.html')

@app.route('/api/process_frame', methods=['POST'])
def process_frame():
    try:
        # Verificar que se recibió un archivo
        frame = None
        exercise_type = 'flexiones'
        
        # Handle file upload (FormData from camera)
        if 'frame' in request.files:
            file = request.files['frame']
            exercise_type = request.form.get('exercise_type', 'flexiones')
            
            # Convert file to numpy array
            file_bytes = file.read()
            if len(file_bytes) == 0:
                return jsonify({'error': 'Archivo vacío'}), 400
                
            nparr = np.frombuffer(file_bytes, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
        # Also handle 'image' for compatibility
        elif 'image' in request.files:
            file = request.files['image']
            exercise_type = request.form.get('exercise_type', 'flexiones')
            
            # Convert file to numpy array
            file_bytes = file.read()
            if len(file_bytes) == 0:
                return jsonify({'error': 'Archivo vacío'}), 400
                
            nparr = np.frombuffer(file_bytes, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
        # Handle JSON data (legacy support)
        elif request.is_json:
            data = request.get_json()
            
            if 'frame' not in data:
                return jsonify({'error': 'No frame data provided'}), 400
            
            # Decode base64 image
            frame_data = data['frame'].split(',')[1]  # Remove data:image/jpeg;base64,
            frame_bytes = base64.b64decode(frame_data)
            
            # Convert to numpy array
            nparr = np.frombuffer(frame_bytes, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            exercise_type = data.get('exercise_type', 'flexiones')
        else:
            return jsonify({'error': 'Invalid request format'}), 400
        
        if frame is None:
            print("ERROR: No se pudo decodificar la imagen")
            return jsonify({'error': 'Imagen inválida'}), 400
        
        print(f"Imagen decodificada: shape={frame.shape}, dtype={frame.dtype}")
        print(f"Ejercicio: {exercise_type}")
        
        # Process frame with MediaPipe and get annotated result (100% Python)
        print("Procesando con MediaPipe...")
        result = mp_processor.process_frame_with_landmarks(frame, exercise_type)
        
        if result is None:
            print("ERROR: MediaPipe no pudo procesar el frame")
            return jsonify({'error': 'Error procesando frame'}), 500
        
        print(f"MediaPipe resultado: {type(result)}")
        return jsonify(result)
        
    except Exception as e:
        print(f"Error en process_frame: {e}")
        return jsonify({'error': f'Error interno: {str(e)}'}), 500
        
        return jsonify(result)
        
    except Exception as e:
        print(f"Error processing frame: {str(e)}")
        print(f"Request content type: {request.content_type}")
        print(f"Request files: {list(request.files.keys())}")
        print(f"Request form: {list(request.form.keys())}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/save_workout', methods=['POST'])
def save_workout():
    try:
        data = request.get_json()
        
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO workouts (exercise_type, repetitions, duration, quality_score)
            VALUES (?, ?, ?, ?)
        ''', (
            data.get('exercise_type'),
            data.get('reps', 0),  # Fixed: use 'reps' instead of 'repetitions'
            data.get('duration', 0),
            data.get('quality_score', 0.0)
        ))
        
        conn.commit()
        workout_id = cursor.lastrowid
        conn.close()
        
        return jsonify({
            'success': True,
            'workout_id': workout_id
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/workout_history')
def workout_history():
    try:
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        # Insertar datos de prueba si no hay entrenamientos
        cursor.execute("SELECT COUNT(*) FROM workouts")
        count = cursor.fetchone()[0]
        
        if count == 0:
            # Insertar algunos entrenamientos de ejemplo
            sample_workouts = [
                ('flexiones', 15, 120, 85.5),
                ('sentadillas', 20, 180, 92.0),
                ('dominadas', 8, 90, 78.5),
                ('flexiones', 12, 100, 88.0),
                ('sentadillas', 25, 200, 95.0)
            ]
            
            cursor.executemany(
                "INSERT INTO workouts (exercise_type, repetitions, duration, quality_score) VALUES (?, ?, ?, ?)",
                sample_workouts
            )
            conn.commit()
        
        cursor.execute('''
            SELECT exercise_type, repetitions, duration, quality_score, timestamp
            FROM workouts
            ORDER BY timestamp DESC
            LIMIT 10
        ''')
        
        workouts = []
        for row in cursor.fetchall():
            workouts.append({
                'exercise_type': row[0],
                'repetitions': row[1],
                'duration': row[2],
                'quality_score': row[3],
                'timestamp': row[4]
            })
        
        conn.close()
        return jsonify({'workouts': workouts})
        
    except Exception as e:
        print(f"Error obteniendo historial: {e}")
        return jsonify({'error': str(e), 'workouts': []}), 500
        
        return jsonify({'workouts': workouts})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats')
def get_stats():
    try:
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        # Total workouts today
        cursor.execute('''
            SELECT COUNT(*) FROM workouts 
            WHERE DATE(timestamp) = DATE('now')
        ''')
        today_workouts = cursor.fetchone()[0]
        
        # Total reps today
        cursor.execute('''
            SELECT COALESCE(SUM(repetitions), 0) FROM workouts 
            WHERE DATE(timestamp) = DATE('now')
        ''')
        today_reps = cursor.fetchone()[0]
        
        # Average quality score today
        cursor.execute('''
            SELECT COALESCE(AVG(quality_score), 0) FROM workouts 
            WHERE DATE(timestamp) = DATE('now')
        ''')
        avg_quality = cursor.fetchone()[0]
        
        # Total time today (in minutes)
        cursor.execute('''
            SELECT COALESCE(SUM(duration), 0) FROM workouts 
            WHERE DATE(timestamp) = DATE('now')
        ''')
        total_time = cursor.fetchone()[0] // 60  # Convert to minutes
        
        conn.close()
        
        return jsonify({
            'today_workouts': today_workouts,
            'today_reps': today_reps,
            'avg_quality': round(avg_quality, 1),
            'total_time': total_time
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/test')
def test():
    return jsonify({'message': 'Servidor funcionando', 'status': 'OK'})

@app.route('/api/test_history')
def test_history():
    try:
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()
        
        # Verificar si hay datos
        cursor.execute("SELECT COUNT(*) FROM workouts")
        count = cursor.fetchone()[0]
        
        cursor.execute("SELECT * FROM workouts LIMIT 5")
        workouts = cursor.fetchall()
        
        conn.close()
        
        return jsonify({
            'total_workouts': count,
            'sample_workouts': workouts,
            'status': 'OK'
        })
        
    except Exception as e:
        return jsonify({'error': str(e), 'status': 'ERROR'}), 500

if __name__ == '__main__':
    print("Iniciando Nutrikinesis...")
    
    # Inicializar base de datos
    if init_db():
        print("Base de datos lista")
    else:
        print("Error con base de datos - continuando sin persistencia")
    
    # Verificar MediaPipe
    try:
        print("Verificando MediaPipe...")
        # Test básico
        test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        mp_processor.process_frame_with_landmarks(test_frame, 'flexiones')
        print("MediaPipe funcionando")
    except Exception as e:
        print(f"Error con MediaPipe: {e}")
    
    print("Servidor iniciado en http://127.0.0.1:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
