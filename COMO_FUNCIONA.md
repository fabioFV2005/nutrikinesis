# 🏋️‍♂️ NUTRIKINESIS - Cómo Funciona el Sistema

## 📋 **Resumen del Sistema**

**Nutrikinesis** es una aplicación web de gimnasio que utiliza **MediaPipe** para analizar ejercicios en tiempo real y dar feedback sobre la técnica. 

### **¿Se usa Agora?** 
**NO** - Aunque el SDK estaba cargado antes, **NO se utiliza**. El sistema usa **MediaDevices API** nativo del navegador que es más simple y efectivo.

---

## 🔧 **Arquitectura del Sistema**

### **Backend (Python Flask)**
```
app.py (Servidor principal)
├── MediaPipe processor (mediapipe_processor.py)
├── Base de datos SQLite (database.db)
└── API endpoints para frontend
```

### **Frontend (HTML/CSS/JavaScript)**
```
templates/
├── index.html (Dashboard principal)
└── workout.html (Sesión de entrenamiento)

static/
├── css/style.css (Estilos)
└── js/camera_simple.js (Manejo de cámara)
```

---

## 🚀 **Flujo de Funcionamiento**

### **1. Inicio del Sistema**
```
1. Usuario abre http://127.0.0.1:5000
2. Flask carga la página principal (Nutrikinesis Dashboard)
3. Backend inicializa:
   ✅ Base de datos SQLite
   ✅ MediaPipe processor
   ✅ Verificación de componentes
```

### **2. Activación de Cámara**
```
Usuario → Clic "Start Camera"
↓
JavaScript solicita permisos de cámara
↓
navigator.mediaDevices.getUserMedia()
↓ 
Configuraciones progresivas:
- Ideal: 640x480 a 15 FPS
- Media: 640x480 a 10 FPS  
- Básica: 320x240
- Mínima: Cualquier resolución
↓
Cámara activada → ✅ Mensaje temporal "Cámara lista"
```

### **3. Selección de Ejercicio**
```
Usuario selecciona: Flexiones | Sentadillas | Dominadas
↓
currentExercise se actualiza
↓
Sistema listo para procesar
```

### **4. Procesamiento de Video en Tiempo Real**
```
Cada 125ms (8 FPS):
↓
JavaScript captura frame del video
↓
Canvas oculto procesa la imagen
↓
Convierte a JPEG (calidad 80%)
↓
Envía FormData a /api/process_frame
```

### **5. Procesamiento Backend (MediaPipe)**
```
Flask recibe POST /api/process_frame
↓
Decodifica imagen JPEG → OpenCV frame
↓
MediaPipe procesa:
- Detecta pose humana (33 landmarks)
- Analiza ángulos de articulaciones
- Calcula repeticiones
- Evalúa calidad de forma
↓
Dibuja landmarks en imagen:
- Conexiones: líneas azules
- Puntos clave: círculos rojos
- Evaluación: colores según calidad
↓
Codifica imagen anotada → base64
↓
Retorna JSON con:
{
  "annotated_image": "data:image/jpeg;base64,/9j/4AAQ...",
  "count": 5,
  "quality_score": 85,
  "stage": "up",
  "feedback": "Mantén la espalda recta"
}
```

### **6. Actualización Frontend**
```
JavaScript recibe respuesta
↓
Actualiza imagen con landmarks
↓
Actualiza contadores en UI:
- Repeticiones
- Calidad (%)
- Stage actual
- Feedback en tiempo real
```

---

## 🗄️ **Base de Datos (SQLite)**

### **Tabla: workouts**
```sql
- id: INTEGER PRIMARY KEY
- exercise_type: TEXT (flexiones/sentadillas/dominadas)
- repetitions: INTEGER (número de reps)
- duration: INTEGER (segundos)
- quality_score: REAL (0.0-100.0)
- timestamp: DATETIME
```

### **Tabla: sessions**
```sql
- id: INTEGER PRIMARY KEY
- start_time: DATETIME
- end_time: DATETIME
- total_exercises: INTEGER
- total_reps: INTEGER
- avg_quality: REAL
```

---

## 🛠️ **API Endpoints**

### **GET /**
- Página principal (Dashboard)

### **GET /workout**
- Página de entrenamiento

### **POST /api/process_frame**
- Recibe: FormData con imagen + exercise_type
- Procesa: MediaPipe analysis
- Retorna: JSON con landmarks y métricas

### **GET /api/stats**
- Retorna: Estadísticas del día
```json
{
  "today_workouts": 3,
  "today_reps": 45,
  "avg_quality": 87.5,
  "total_time": 25
}
```

### **POST /api/save_workout**
- Guarda sesión completa en BD

### **GET /api/workout_history**
- Retorna historial de entrenamientos

---

## ⚡ **Optimizaciones Implementadas**

### **Performance**
- **8 FPS processing** (cada 125ms) para estabilidad
- **Calidad JPEG 80%** para balance velocidad/calidad
- **Canvas oculto** para procesamiento eficiente
- **Sin frame skipping** para máxima fluidez

### **UX Mejorada**
- **Mensajes temporales** en lugar de alertas persistentes
- **Auto-clear de estados** después de 2-3 segundos
- **Manejo robusto de errores** de cámara
- **Feedback visual** en tiempo real

### **Error Handling**
- **Configuraciones progresivas** de cámara
- **Validación de permisos** detallada
- **Fallbacks** para diferentes dispositivos
- **Logging detallado** para debugging

---

## 🔍 **Tecnologías Utilizadas**

### **Backend**
- **Flask** 2.3.3 - Servidor web
- **MediaPipe** 0.10.7 - Análisis de pose 
- **OpenCV** 4.8.1 - Procesamiento de imagen
- **SQLite** - Base de datos
- **NumPy** - Operaciones numéricas

### **Frontend**
- **HTML5** - Estructura
- **CSS3** - Estilos responsivos
- **JavaScript ES6** - Lógica de cliente
- **MediaDevices API** - Acceso a cámara
- **Canvas API** - Procesamiento de imagen
- **FormData API** - Envío de archivos

### **NO se usa**
- ❌ **Agora.io** (cargado pero no utilizado)
- ❌ **WebRTC** complejo
- ❌ **Socket.io** (no necesario)

---

## 🚦 **Estado Actual del Sistema**

### **✅ Funcionando Correctamente**
- Detección de pose MediaPipe
- Cámara sin alertas persistentes
- Base de datos conectada
- Procesamiento en tiempo real
- Landmarks fluidos sin parpadeo
- Manejo de errores robusto

### **🎯 Flujo Completo**
1. **Inicio** → Sistema verifica componentes
2. **Cámara** → Activación sin alertas molestas
3. **Ejercicio** → Selección y configuración
4. **Procesamiento** → 8 FPS estable con landmarks
5. **Feedback** → Tiempo real sin interrupciones
6. **Persistencia** → Datos guardados en BD

---

## 📝 **Cómo Usar**

1. **Iniciar servidor**: `python app.py`
2. **Abrir navegador**: http://127.0.0.1:5000
3. **Ir a entrenar**: Clic en "Entrenar"
4. **Activar cámara**: Clic "Start Camera" 
5. **Seleccionar ejercicio**: Flexiones/Sentadillas/Dominadas
6. **Iniciar entrenamiento**: Los landmarks aparecen automáticamente
7. **Ver feedback**: Repeticiones, calidad y consejos en tiempo real

¡El sistema ahora está optimizado y funciona de manera fluida! 🎉
