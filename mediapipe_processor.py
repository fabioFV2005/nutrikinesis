import mediapipe as mp
import cv2
import numpy as np
import math
import base64

# Global MediaPipe setup
mp_drawing = mp.solutions.drawing_utils
mp_pose = mp.solutions.pose

def calculate_angle(a, b, c):
    """Calculate angle between three points"""
    a = np.array(a)
    b = np.array(b)
    c = np.array(c)
    
    radians = np.arctan2(c[1]-b[1], c[0]-b[0]) - np.arctan2(a[1]-b[1], a[0]-b[0])
    angle = np.abs(radians*180.0/np.pi)
    
    if angle > 180.0:
        angle = 360-angle
        
    return angle 

class MediaPipeProcessor:
    def __init__(self):
        self.mp_pose = mp.solutions.pose
        self.mp_drawing = mp.solutions.drawing_utils
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=2,  # Usar modelo más complejo para mejor precisión
            smooth_landmarks=True,
            enable_segmentation=False,
            smooth_segmentation=True,
            min_detection_confidence=0.7,  # Aumentar confianza de detección
            min_tracking_confidence=0.7    # Aumentar confianza de seguimiento
        )
        
        # Exercise counters and states - Enfoque en los 3 ejercicios principales
        self.exercise_counters = {
            'flexiones': {'count': 0, 'stage': None, 'quality_scores': []},
            'sentadillas': {'count': 0, 'stage': None, 'quality_scores': []},
            'dominadas': {'count': 0, 'stage': None, 'quality_scores': []},
            # Mantener compatibilidad con nombres en inglés
            'pushups': {'count': 0, 'stage': None, 'quality_scores': []},
            'squats': {'count': 0, 'stage': None, 'quality_scores': []},
            'pullups': {'count': 0, 'stage': None, 'quality_scores': []}
        }
        
        # Frame processing settings for stability
        self.frame_skip_counter = 0
        self.process_every_n_frames = 1  # Procesar cada frame para máxima fluidez
    
    def process_frame(self, frame, exercise_type):
        """Process a single frame and return exercise data"""
        try:
            # Convert BGR to RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Process the frame
            results = self.pose.process(rgb_frame)
            
            if results.pose_landmarks:
                landmarks = results.pose_landmarks.landmark
                
                # Extract key landmarks
                landmarks_dict = self.extract_landmarks(landmarks)
                
                # Process specific exercise - Mapear nombres en español a inglés
                exercise_mapping = {
                    'flexiones': 'pushups',
                    'sentadillas': 'squats', 
                    'dominadas': 'pullups'
                }
                
                # Usar el nombre mapeado o el original
                mapped_exercise = exercise_mapping.get(exercise_type, exercise_type)
                
                # Process specific exercise
                if mapped_exercise in ['pushups', 'flexiones']:
                    exercise_data = self.process_flexiones(landmarks_dict, exercise_type)
                elif mapped_exercise in ['squats', 'sentadillas']:
                    exercise_data = self.process_sentadillas(landmarks_dict, exercise_type)
                elif mapped_exercise in ['pullups', 'dominadas']:
                    exercise_data = self.process_dominadas(landmarks_dict, exercise_type)
                else:
                    exercise_data = {'error': f'Ejercicio no soportado: {exercise_type}'}
                
                # Add pose landmarks for visualization
                exercise_data['pose_landmarks'] = self.landmarks_to_dict(landmarks)
                
                return exercise_data
            else:
                counter_key = exercise_type if exercise_type in self.exercise_counters else 'pushups'
                return {
                    'pose_detected': False,
                    'message': 'No se detecta pose. Asegúrate de estar visible en la cámara.',
                    'count': self.exercise_counters[counter_key]['count'],
                    'quality_score': 0,
                    'exercise': exercise_type
                }
                
        except Exception as e:
            return {'error': f'Error de procesamiento: {str(e)}'}
    
    def process_flexiones(self, landmarks, exercise_type):
        """Analizar flexiones (push-ups) y contar repeticiones"""
        try:
            # Calcular ángulo del codo (promedio de ambos brazos)
            left_elbow_angle = calculate_angle(
                landmarks['left_shoulder'], landmarks['left_elbow'], landmarks['left_wrist']
            )
            right_elbow_angle = calculate_angle(
                landmarks['right_shoulder'], landmarks['right_elbow'], landmarks['right_wrist']
            )
            
            avg_elbow_angle = (left_elbow_angle + right_elbow_angle) / 2
            
            counter_key = exercise_type if exercise_type in self.exercise_counters else 'pushups'
            counter = self.exercise_counters[counter_key]
            
            # Lógica de flexiones mejorada
            if avg_elbow_angle > 160 and counter['stage'] == 'down':
                counter['stage'] = 'up'
                counter['count'] += 1
            elif avg_elbow_angle < 90 and counter['stage'] != 'down':
                counter['stage'] = 'down'
            elif counter['stage'] is None:
                counter['stage'] = 'up' if avg_elbow_angle > 160 else 'down'
            
            # Evaluación de calidad
            quality_score = self.assess_flexiones_quality(landmarks, avg_elbow_angle)
            counter['quality_scores'].append(quality_score)
            
            # Mantener solo las últimas 10 puntuaciones
            if len(counter['quality_scores']) > 10:
                counter['quality_scores'] = counter['quality_scores'][-10:]
            
            avg_quality = sum(counter['quality_scores']) / len(counter['quality_scores'])
            
            return {
                'exercise': exercise_type,
                'count': counter['count'],
                'stage': counter['stage'],
                'elbow_angle': round(avg_elbow_angle, 1),
                'quality_score': round(avg_quality, 1),
                'pose_detected': True,
                'feedback': self.get_flexiones_feedback(avg_elbow_angle, quality_score)
            }
            
        except Exception as e:
            return {'error': f'Error en análisis de flexiones: {str(e)}'}
    
    def process_sentadillas(self, landmarks, exercise_type):
        """Analizar sentadillas (squats) y contar repeticiones"""
        try:
            # Calcular ángulo de la rodilla (promedio de ambas piernas)
            left_knee_angle = calculate_angle(
                landmarks['left_hip'], landmarks['left_knee'], landmarks['left_ankle']
            )
            right_knee_angle = calculate_angle(
                landmarks['right_hip'], landmarks['right_knee'], landmarks['right_ankle']
            )
            
            avg_knee_angle = (left_knee_angle + right_knee_angle) / 2
            
            counter_key = exercise_type if exercise_type in self.exercise_counters else 'squats'
            counter = self.exercise_counters[counter_key]
            
            # Lógica de sentadillas mejorada
            if avg_knee_angle > 160 and counter['stage'] == 'down':
                counter['stage'] = 'up'
                counter['count'] += 1
            elif avg_knee_angle < 100 and counter['stage'] != 'down':
                counter['stage'] = 'down'
            elif counter['stage'] is None:
                counter['stage'] = 'up' if avg_knee_angle > 160 else 'down'
            
            # Evaluación de calidad
            quality_score = self.assess_sentadillas_quality(landmarks, avg_knee_angle)
            counter['quality_scores'].append(quality_score)
            
            if len(counter['quality_scores']) > 10:
                counter['quality_scores'] = counter['quality_scores'][-10:]
            
            avg_quality = sum(counter['quality_scores']) / len(counter['quality_scores'])
            
            return {
                'exercise': exercise_type,
                'count': counter['count'],
                'stage': counter['stage'],
                'knee_angle': round(avg_knee_angle, 1),
                'quality_score': round(avg_quality, 1),
                'pose_detected': True,
                'feedback': self.get_sentadillas_feedback(avg_knee_angle, quality_score)
            }
            
        except Exception as e:
            return {'error': f'Error en análisis de sentadillas: {str(e)}'}
    
    def process_dominadas(self, landmarks, exercise_type):
        """Analizar dominadas (pull-ups) y contar repeticiones"""
        try:
            # Para dominadas, analizamos la posición de las muñecas respecto a los hombros
            # y el ángulo de los codos
            left_elbow_angle = calculate_angle(
                landmarks['left_shoulder'], landmarks['left_elbow'], landmarks['left_wrist']
            )
            right_elbow_angle = calculate_angle(
                landmarks['right_shoulder'], landmarks['right_elbow'], landmarks['right_wrist']
            )
            
            avg_elbow_angle = (left_elbow_angle + right_elbow_angle) / 2
            
            # Altura relativa de las muñecas respecto a los hombros
            wrist_height = (landmarks['left_wrist'][1] + landmarks['right_wrist'][1]) / 2
            shoulder_height = (landmarks['left_shoulder'][1] + landmarks['right_shoulder'][1]) / 2
            relative_height = shoulder_height - wrist_height
            
            counter_key = exercise_type if exercise_type in self.exercise_counters else 'pullups'
            counter = self.exercise_counters[counter_key]
            
            # Lógica de dominadas
            if relative_height > 0.1 and avg_elbow_angle < 90 and counter['stage'] == 'down':
                counter['stage'] = 'up'
                counter['count'] += 1
            elif relative_height < 0.05 and avg_elbow_angle > 150 and counter['stage'] != 'down':
                counter['stage'] = 'down'
            elif counter['stage'] is None:
                counter['stage'] = 'up' if relative_height > 0.1 else 'down'
            
            # Evaluación de calidad
            quality_score = self.assess_dominadas_quality(landmarks, avg_elbow_angle, relative_height)
            counter['quality_scores'].append(quality_score)
            
            if len(counter['quality_scores']) > 10:
                counter['quality_scores'] = counter['quality_scores'][-10:]
            
            avg_quality = sum(counter['quality_scores']) / len(counter['quality_scores'])
            
            return {
                'exercise': exercise_type,
                'count': counter['count'],
                'stage': counter['stage'],
                'elbow_angle': round(avg_elbow_angle, 1),
                'relative_height': round(relative_height, 3),
                'quality_score': round(avg_quality, 1),
                'pose_detected': True,
                'feedback': self.get_dominadas_feedback(avg_elbow_angle, relative_height, quality_score)
            }
            
        except Exception as e:
            return {'error': f'Error en análisis de dominadas: {str(e)}'}
    
    def extract_landmarks(self, landmarks):
        """Extract key landmarks for exercise analysis"""
        return {
            'left_shoulder': [landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].x,
                            landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value].y],
            'right_shoulder': [landmarks[self.mp_pose.PoseLandmark.RIGHT_SHOULDER.value].x,
                             landmarks[self.mp_pose.PoseLandmark.RIGHT_SHOULDER.value].y],
            'left_elbow': [landmarks[self.mp_pose.PoseLandmark.LEFT_ELBOW.value].x,
                          landmarks[self.mp_pose.PoseLandmark.LEFT_ELBOW.value].y],
            'right_elbow': [landmarks[self.mp_pose.PoseLandmark.RIGHT_ELBOW.value].x,
                           landmarks[self.mp_pose.PoseLandmark.RIGHT_ELBOW.value].y],
            'left_wrist': [landmarks[self.mp_pose.PoseLandmark.LEFT_WRIST.value].x,
                          landmarks[self.mp_pose.PoseLandmark.LEFT_WRIST.value].y],
            'right_wrist': [landmarks[self.mp_pose.PoseLandmark.RIGHT_WRIST.value].x,
                           landmarks[self.mp_pose.PoseLandmark.RIGHT_WRIST.value].y],
            'left_hip': [landmarks[self.mp_pose.PoseLandmark.LEFT_HIP.value].x,
                        landmarks[self.mp_pose.PoseLandmark.LEFT_HIP.value].y],
            'right_hip': [landmarks[self.mp_pose.PoseLandmark.RIGHT_HIP.value].x,
                         landmarks[self.mp_pose.PoseLandmark.RIGHT_HIP.value].y],
            'left_knee': [landmarks[self.mp_pose.PoseLandmark.LEFT_KNEE.value].x,
                         landmarks[self.mp_pose.PoseLandmark.LEFT_KNEE.value].y],
            'right_knee': [landmarks[self.mp_pose.PoseLandmark.RIGHT_KNEE.value].x,
                          landmarks[self.mp_pose.PoseLandmark.RIGHT_KNEE.value].y],
            'left_ankle': [landmarks[self.mp_pose.PoseLandmark.LEFT_ANKLE.value].x,
                          landmarks[self.mp_pose.PoseLandmark.LEFT_ANKLE.value].y],
            'right_ankle': [landmarks[self.mp_pose.PoseLandmark.RIGHT_ANKLE.value].x,
                           landmarks[self.mp_pose.PoseLandmark.RIGHT_ANKLE.value].y],
            'nose': [landmarks[self.mp_pose.PoseLandmark.NOSE.value].x,
                    landmarks[self.mp_pose.PoseLandmark.NOSE.value].y]
        }
    
    def assess_flexiones_quality(self, landmarks, elbow_angle):
        """Evaluar la calidad de las flexiones"""
        score = 100
        
        # Verificar rango de ángulo del codo
        if elbow_angle < 60 or elbow_angle > 180:
            score -= 20
        
        # Verificar alineación corporal (línea recta de cabeza a pies)
        body_alignment = self.check_body_alignment(landmarks)
        if body_alignment < 0.8:
            score -= 30
        
        # Verificar posición de las manos (deben estar aproximadamente a la altura de los hombros)
        hand_position = self.check_hand_position_flexiones(landmarks)
        if hand_position < 0.7:
            score -= 20
        
        return max(0, score)
    
    def assess_sentadillas_quality(self, landmarks, knee_angle):
        """Evaluar la calidad de las sentadillas"""
        score = 100
        
        # Verificar profundidad (ángulo de rodilla debe llegar por debajo de 90 grados)
        if knee_angle > 100:
            score -= 25
        
        # Verificar seguimiento de rodillas (rodillas deben seguir la línea de los pies)
        knee_tracking = self.check_knee_tracking(landmarks)
        if knee_tracking < 0.8:
            score -= 25
        
        # Verificar postura del torso (debe mantenerse recto)
        torso_posture = self.check_torso_posture(landmarks)
        if torso_posture < 0.7:
            score -= 20
        
        return max(0, score)
    
    def assess_dominadas_quality(self, landmarks, elbow_angle, relative_height):
        """Evaluar la calidad de las dominadas"""
        score = 100
        
        # Verificar rango completo de movimiento
        if relative_height < 0.08:  # No suficiente altura
            score -= 30
        
        # Verificar ángulo de codos en la posición superior
        if elbow_angle > 100:  # Codos no suficientemente flexionados
            score -= 20
        
        # Verificar alineación corporal
        body_alignment = self.check_body_alignment(landmarks)
        if body_alignment < 0.7:
            score -= 25
        
        # Verificar posición de las manos (deben estar por encima de los hombros)
        hand_position = self.check_hand_position_dominadas(landmarks)
        if hand_position < 0.6:
            score -= 25
        
        return max(0, score)
    
    def check_hand_position_flexiones(self, landmarks):
        """Verificar la posición de las manos para flexiones"""
        try:
            # Las manos deben estar aproximadamente a la altura de los hombros
            left_hand_y = landmarks['left_wrist'][1]
            right_hand_y = landmarks['right_wrist'][1]
            left_shoulder_y = landmarks['left_shoulder'][1]
            right_shoulder_y = landmarks['right_shoulder'][1]
            
            avg_hand_y = (left_hand_y + right_hand_y) / 2
            avg_shoulder_y = (left_shoulder_y + right_shoulder_y) / 2
            
            # Verificar que las manos estén cerca de la altura de los hombros
            height_diff = abs(avg_hand_y - avg_shoulder_y)
            
            return max(0, 1.0 - height_diff * 2)
        except:
            return 0.5
    
    def check_hand_position_dominadas(self, landmarks):
        """Verificar la posición de las manos para dominadas"""
        try:
            # Para dominadas, las manos deben estar por encima de los hombros
            left_hand_y = landmarks['left_wrist'][1]
            right_hand_y = landmarks['right_wrist'][1]
            left_shoulder_y = landmarks['left_shoulder'][1]
            right_shoulder_y = landmarks['right_shoulder'][1]
            
            avg_hand_y = (left_hand_y + right_hand_y) / 2
            avg_shoulder_y = (left_shoulder_y + right_shoulder_y) / 2
            
            # Las manos deben estar por encima de los hombros (menor valor Y)
            if avg_hand_y < avg_shoulder_y:
                return 1.0
            else:
                return max(0, 1.0 - (avg_hand_y - avg_shoulder_y) * 3)
        except:
            return 0.5
    
    def check_torso_posture(self, landmarks):
        """Verificar la postura del torso"""
        try:
            # Calcular la inclinación del torso usando hombros y caderas
            shoulder_center_x = (landmarks['left_shoulder'][0] + landmarks['right_shoulder'][0]) / 2
            shoulder_center_y = (landmarks['left_shoulder'][1] + landmarks['right_shoulder'][1]) / 2
            hip_center_x = (landmarks['left_hip'][0] + landmarks['right_hip'][0]) / 2
            hip_center_y = (landmarks['left_hip'][1] + landmarks['right_hip'][1]) / 2
            
            # Calcular el ángulo del torso
            torso_angle = abs(np.arctan2(hip_center_x - shoulder_center_x, hip_center_y - shoulder_center_y) * 180 / np.pi)
            
            # El torso debe estar relativamente vertical (ángulo cerca de 90 grados)
            if 80 <= torso_angle <= 100:
                return 1.0
            else:
                return max(0, 1.0 - abs(90 - torso_angle) / 30)
        except:
            return 0.5
    
    def get_flexiones_feedback(self, elbow_angle, quality_score):
        """Proporcionar feedback para flexiones"""
        if quality_score >= 80:
            return "¡Excelente forma! ¡Sigue así!"
        elif elbow_angle > 160:
            return "Baja más el cuerpo - apunta a 90° en los codos"
        elif elbow_angle < 60:
            return "Sube más - extiende completamente los brazos"
        else:
            return "Mantén el cuerpo recto y alineado"
    
    def get_sentadillas_feedback(self, knee_angle, quality_score):
        """Proporcionar feedback para sentadillas"""
        if quality_score >= 80:
            return "¡Sentadillas perfectas! ¡Excelente profundidad y forma!"
        elif knee_angle > 100:
            return "Baja más - hasta que los muslos estén paralelos al suelo"
        else:
            return "¡Buena profundidad! Mantén las rodillas alineadas con los pies"
    
    def get_dominadas_feedback(self, elbow_angle, relative_height, quality_score):
        """Proporcionar feedback para dominadas"""
        if quality_score >= 80:
            return "¡Dominadas perfectas! ¡Excelente rango de movimiento!"
        elif relative_height < 0.08:
            return "Sube más - la barbilla debe pasar por encima de la barra"
        elif elbow_angle > 100:
            return "Flexiona más los codos en la posición superior"
        else:
            return "Mantén el cuerpo recto y controlado durante el movimiento"
    
    def check_body_alignment(self, landmarks):
        """Check if body is properly aligned"""
        try:
            # Calculate alignment score based on shoulder-hip-ankle alignment
            shoulder_y = (landmarks['left_shoulder'][1] + landmarks['right_shoulder'][1]) / 2
            hip_y = (landmarks['left_hip'][1] + landmarks['right_hip'][1]) / 2
            ankle_y = (landmarks['left_ankle'][1] + landmarks['right_ankle'][1]) / 2
            
            # Check if points are roughly in line
            alignment_score = 1.0 - abs(shoulder_y - hip_y) - abs(hip_y - ankle_y)
            
            return max(0, min(1, alignment_score))
        except:
            return 0.5
    
    def check_knee_tracking(self, landmarks):
        """Check if knees track properly during squats"""
        try:
            # Simplified knee tracking check
            left_knee_x = landmarks['left_knee'][0]
            left_ankle_x = landmarks['left_ankle'][0]
            right_knee_x = landmarks['right_knee'][0]
            right_ankle_x = landmarks['right_ankle'][0]
            
            # Knees should be roughly above ankles
            left_alignment = 1.0 - abs(left_knee_x - left_ankle_x)
            right_alignment = 1.0 - abs(right_knee_x - right_ankle_x)
            
            return (left_alignment + right_alignment) / 2
        except:
            return 0.5
    
    def get_pushup_feedback(self, elbow_angle, quality_score):
        """Provide pushup form feedback"""
        if quality_score >= 80:
            return "Excellent form! Keep it up!"
        elif elbow_angle > 160:
            return "Lower your body more - aim for 90° at the elbows"
        elif elbow_angle < 60:
            return "Push up higher - extend your arms fully"
        else:
            return "Focus on straight body alignment"
    
    def get_squat_feedback(self, knee_angle, quality_score):
        """Provide squat form feedback"""
        if quality_score >= 80:
            return "Perfect squats! Great depth and form!"
        elif knee_angle > 100:
            return "Go deeper - squat until thighs are parallel to ground"
        else:
            return "Good depth! Keep your knees tracking over your toes"
    
    def get_plank_feedback(self, quality_score):
        """Provide plank form feedback"""
        if quality_score >= 80:
            return "Perfect plank! Hold that position!"
        else:
            return "Keep your body straight - avoid sagging hips"
    
    def get_situp_feedback(self, torso_angle, quality_score):
        """Provide situp form feedback"""
        if quality_score >= 80:
            return "Great situps! Full range of motion!"
        else:
            return "Sit up higher - bring your chest toward your knees"
    
    def get_burpee_feedback(self, quality_score):
        """Provide burpee form feedback"""
        if quality_score >= 80:
            return "Explosive burpees! Keep the intensity!"
        else:
            return "Focus on smooth transitions between positions"
    
    def landmarks_to_dict(self, landmarks):
        """Convert MediaPipe landmarks to dictionary for JSON serialization with correct coordinates"""
        landmarks_dict = {}
        for i, landmark in enumerate(landmarks):
            landmarks_dict[str(i)] = {
                'x': float(landmark.x),
                'y': float(landmark.y),
                'z': float(landmark.z),
                'visibility': float(landmark.visibility)
            }
        return landmarks_dict
    
    def draw_landmarks_on_frame(self, frame, landmarks):
        """Draw MediaPipe landmarks directly on the frame using Python with all details"""
        if landmarks is None:
            return frame
        
        # Convert frame to RGB for MediaPipe
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Create a Results object to use with mp_drawing
        class Results:
            def __init__(self, pose_landmarks):
                self.pose_landmarks = pose_landmarks
        
        results = Results(landmarks)
        
        # Draw the pose annotation on the image with enhanced visibility
        annotated_frame = rgb_frame.copy()
        
        # Custom drawing specifications for better visibility
        landmark_drawing_spec = mp_drawing.DrawingSpec(
            color=(0, 255, 0),      # Verde brillante para puntos
            thickness=3,             # Más grueso
            circle_radius=4          # Círculos más grandes
        )
        
        connection_drawing_spec = mp_drawing.DrawingSpec(
            color=(255, 0, 0),      # Rojo brillante para conexiones
            thickness=3,             # Líneas más gruesas
            circle_radius=2
        )
        
        # Dibujar todas las conexiones y landmarks
        mp_drawing.draw_landmarks(
            annotated_frame,
            results.pose_landmarks,
            mp_pose.POSE_CONNECTIONS,
            landmark_drawing_spec=landmark_drawing_spec,
            connection_drawing_spec=connection_drawing_spec
        )
        
        # Dibujar landmarks faciales adicionales para mayor detalle
        if results.pose_landmarks:
            landmarks_array = results.pose_landmarks.landmark
            h, w, _ = annotated_frame.shape
            
            # Puntos faciales específicos
            face_landmarks = [
                mp_pose.PoseLandmark.NOSE,
                mp_pose.PoseLandmark.LEFT_EYE_INNER,
                mp_pose.PoseLandmark.LEFT_EYE,
                mp_pose.PoseLandmark.LEFT_EYE_OUTER,
                mp_pose.PoseLandmark.RIGHT_EYE_INNER,
                mp_pose.PoseLandmark.RIGHT_EYE,
                mp_pose.PoseLandmark.RIGHT_EYE_OUTER,
                mp_pose.PoseLandmark.LEFT_EAR,
                mp_pose.PoseLandmark.RIGHT_EAR,
                mp_pose.PoseLandmark.MOUTH_LEFT,
                mp_pose.PoseLandmark.MOUTH_RIGHT
            ]
            
            # Dibujar puntos faciales adicionales
            for landmark_idx in face_landmarks:
                landmark = landmarks_array[landmark_idx.value]
                if landmark.visibility > 0.5:
                    x = int(landmark.x * w)
                    y = int(landmark.y * h)
                    cv2.circle(annotated_frame, (x, y), 3, (255, 255, 0), -1)  # Amarillo
            
            # Dibujar puntos de manos y pies con mayor detalle
            hand_foot_landmarks = [
                mp_pose.PoseLandmark.LEFT_THUMB,
                mp_pose.PoseLandmark.LEFT_PINKY,
                mp_pose.PoseLandmark.LEFT_INDEX,
                mp_pose.PoseLandmark.RIGHT_THUMB,
                mp_pose.PoseLandmark.RIGHT_PINKY,
                mp_pose.PoseLandmark.RIGHT_INDEX,
                mp_pose.PoseLandmark.LEFT_HEEL,
                mp_pose.PoseLandmark.LEFT_FOOT_INDEX,
                mp_pose.PoseLandmark.RIGHT_HEEL,
                mp_pose.PoseLandmark.RIGHT_FOOT_INDEX
            ]
            
            for landmark_idx in hand_foot_landmarks:
                landmark = landmarks_array[landmark_idx.value]
                if landmark.visibility > 0.5:
                    x = int(landmark.x * w)
                    y = int(landmark.y * h)
                    cv2.circle(annotated_frame, (x, y), 3, (0, 255, 255), -1)  # Cian
        
        # Convert back to BGR for OpenCV
        final_frame = cv2.cvtColor(annotated_frame, cv2.COLOR_RGB2BGR)
        return final_frame
    
    def process_frame_with_landmarks(self, frame, exercise_type):
        """Process frame and return both analysis data and annotated frame"""
        try:
            # Skip frames for stability
            self.frame_skip_counter += 1
            if self.frame_skip_counter < self.process_every_n_frames:
                # Return previous result or basic frame
                _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
                frame_b64 = base64.b64encode(buffer).decode('utf-8')
                counter_key = exercise_type if exercise_type in self.exercise_counters else 'pushups'
                return {
                    'pose_detected': False,
                    'message': 'Procesando...',
                    'count': self.exercise_counters[counter_key]['count'],
                    'quality_score': 0,
                    'exercise': exercise_type,
                    'annotated_image': frame_b64,  # Added this
                    'annotated_frame': f"data:image/jpeg;base64,{frame_b64}",
                    'skipped_frame': True
                }
            
            self.frame_skip_counter = 0
            
            # Resize frame for better processing speed while maintaining quality
            height, width = frame.shape[:2]
            if width > 640:
                scale = 640 / width
                new_width = 640
                new_height = int(height * scale)
                frame_resized = cv2.resize(frame, (new_width, new_height))
            else:
                frame_resized = frame.copy()
            
            # Convert BGR to RGB
            rgb_frame = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2RGB)
            
            # Process the frame
            results = self.pose.process(rgb_frame)
            
            if results.pose_landmarks:
                # Scale landmarks back to original size if resized
                if width > 640:
                    original_landmarks = results.pose_landmarks
                    # Draw on original size frame
                    annotated_frame = self.draw_landmarks_on_frame(frame, original_landmarks)
                else:
                    annotated_frame = self.draw_landmarks_on_frame(frame_resized, results.pose_landmarks)
                
                # Convert annotated frame to base64 with optimized quality
                _, buffer = cv2.imencode('.jpg', annotated_frame, [cv2.IMWRITE_JPEG_QUALITY, 75])  # Reducir calidad para mejor rendimiento
                annotated_frame_b64 = base64.b64encode(buffer).decode('utf-8')
                
                # Get landmarks data
                landmarks = results.pose_landmarks.landmark
                landmarks_dict = self.extract_landmarks(landmarks)
                
                # Process exercise analysis
                exercise_mapping = {
                    'flexiones': 'pushups',
                    'sentadillas': 'squats', 
                    'dominadas': 'pullups'
                }
                
                mapped_exercise = exercise_mapping.get(exercise_type, exercise_type)
                
                if mapped_exercise in ['pushups', 'flexiones']:
                    exercise_data = self.process_flexiones(landmarks_dict, exercise_type)
                elif mapped_exercise in ['squats', 'sentadillas']:
                    exercise_data = self.process_sentadillas(landmarks_dict, exercise_type)
                elif mapped_exercise in ['pullups', 'dominadas']:
                    exercise_data = self.process_dominadas(landmarks_dict, exercise_type)
                else:
                    exercise_data = {'error': f'Ejercicio no soportado: {exercise_type}'}
                
                # Add annotated frame and landmarks with correct orientation
                exercise_data['annotated_image'] = annotated_frame_b64  # Changed from annotated_frame
                exercise_data['annotated_frame'] = f"data:image/jpeg;base64,{annotated_frame_b64}"  # Keep both for compatibility
                exercise_data['pose_landmarks'] = self.landmarks_to_dict(landmarks)
                exercise_data['pose_landmarks_raw'] = {
                    'landmark': [
                        {
                            'x': landmark.x,
                            'y': landmark.y, 
                            'z': landmark.z,
                            'visibility': landmark.visibility
                        } for landmark in landmarks
                    ]
                }
                exercise_data['landmark_count'] = len(landmarks)
                exercise_data['processing_quality'] = 'high'
                
                return exercise_data
            else:
                # No pose detected, return original frame
                _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
                frame_b64 = base64.b64encode(buffer).decode('utf-8')
                
                counter_key = exercise_type if exercise_type in self.exercise_counters else 'pushups'
                return {
                    'pose_detected': False,
                    'message': 'No se detecta pose completa. Ajusta tu posición para estar completamente visible.',
                    'count': self.exercise_counters[counter_key]['count'],
                    'quality_score': 0,
                    'exercise': exercise_type,
                    'annotated_image': frame_b64,  # Added this
                    'annotated_frame': f"data:image/jpeg;base64,{frame_b64}",
                    'processing_quality': 'low'
                }
                
        except Exception as e:
            print(f"Error en procesamiento: {str(e)}")
            return {'error': f'Error de procesamiento: {str(e)}', 'processing_quality': 'error'}
    
    def get_full_landmark_connections(self):
        """Get all MediaPipe pose connections for complete landmark visualization"""
        return [
            # Face connections
            (mp_pose.PoseLandmark.NOSE, mp_pose.PoseLandmark.LEFT_EYE_INNER),
            (mp_pose.PoseLandmark.LEFT_EYE_INNER, mp_pose.PoseLandmark.LEFT_EYE),
            (mp_pose.PoseLandmark.LEFT_EYE, mp_pose.PoseLandmark.LEFT_EYE_OUTER),
            (mp_pose.PoseLandmark.LEFT_EYE_OUTER, mp_pose.PoseLandmark.LEFT_EAR),
            (mp_pose.PoseLandmark.NOSE, mp_pose.PoseLandmark.RIGHT_EYE_INNER),
            (mp_pose.PoseLandmark.RIGHT_EYE_INNER, mp_pose.PoseLandmark.RIGHT_EYE),
            (mp_pose.PoseLandmark.RIGHT_EYE, mp_pose.PoseLandmark.RIGHT_EYE_OUTER),
            (mp_pose.PoseLandmark.RIGHT_EYE_OUTER, mp_pose.PoseLandmark.RIGHT_EAR),
            (mp_pose.PoseLandmark.MOUTH_LEFT, mp_pose.PoseLandmark.MOUTH_RIGHT),
            
            # Body connections
            (mp_pose.PoseLandmark.LEFT_SHOULDER, mp_pose.PoseLandmark.RIGHT_SHOULDER),
            (mp_pose.PoseLandmark.LEFT_SHOULDER, mp_pose.PoseLandmark.LEFT_ELBOW),
            (mp_pose.PoseLandmark.LEFT_ELBOW, mp_pose.PoseLandmark.LEFT_WRIST),
            (mp_pose.PoseLandmark.RIGHT_SHOULDER, mp_pose.PoseLandmark.RIGHT_ELBOW),
            (mp_pose.PoseLandmark.RIGHT_ELBOW, mp_pose.PoseLandmark.RIGHT_WRIST),
            (mp_pose.PoseLandmark.LEFT_SHOULDER, mp_pose.PoseLandmark.LEFT_HIP),
            (mp_pose.PoseLandmark.RIGHT_SHOULDER, mp_pose.PoseLandmark.RIGHT_HIP),
            (mp_pose.PoseLandmark.LEFT_HIP, mp_pose.PoseLandmark.RIGHT_HIP),
            (mp_pose.PoseLandmark.LEFT_HIP, mp_pose.PoseLandmark.LEFT_KNEE),
            (mp_pose.PoseLandmark.LEFT_KNEE, mp_pose.PoseLandmark.LEFT_ANKLE),
            (mp_pose.PoseLandmark.RIGHT_HIP, mp_pose.PoseLandmark.RIGHT_KNEE),
            (mp_pose.PoseLandmark.RIGHT_KNEE, mp_pose.PoseLandmark.RIGHT_ANKLE),
            
            # Hand connections
            (mp_pose.PoseLandmark.LEFT_WRIST, mp_pose.PoseLandmark.LEFT_THUMB),
            (mp_pose.PoseLandmark.LEFT_WRIST, mp_pose.PoseLandmark.LEFT_PINKY),
            (mp_pose.PoseLandmark.LEFT_WRIST, mp_pose.PoseLandmark.LEFT_INDEX),
            (mp_pose.PoseLandmark.RIGHT_WRIST, mp_pose.PoseLandmark.RIGHT_THUMB),
            (mp_pose.PoseLandmark.RIGHT_WRIST, mp_pose.PoseLandmark.RIGHT_PINKY),
            (mp_pose.PoseLandmark.RIGHT_WRIST, mp_pose.PoseLandmark.RIGHT_INDEX),
            
            # Foot connections
            (mp_pose.PoseLandmark.LEFT_ANKLE, mp_pose.PoseLandmark.LEFT_HEEL),
            (mp_pose.PoseLandmark.LEFT_ANKLE, mp_pose.PoseLandmark.LEFT_FOOT_INDEX),
            (mp_pose.PoseLandmark.RIGHT_ANKLE, mp_pose.PoseLandmark.RIGHT_HEEL),
            (mp_pose.PoseLandmark.RIGHT_ANKLE, mp_pose.PoseLandmark.RIGHT_FOOT_INDEX)
        ]
    
    def reset_exercise(self, exercise_type):
        """Reset exercise counter and state"""
        if exercise_type in self.exercise_counters:
            if exercise_type == 'plank':
                self.exercise_counters[exercise_type] = {
                    'start_time': None, 
                    'duration': 0, 
                    'quality_scores': []
                }
            else:
                self.exercise_counters[exercise_type] = {
                    'count': 0, 
                    'stage': 'up' if exercise_type != 'burpees' else 'standing', 
                    'quality_scores': []
                }
