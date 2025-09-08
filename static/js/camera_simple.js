// Sistema de cámara ultra simplificado y robusto
class SimpleCameraManager {
    constructor() {
        this.stream = null;
        this.isActive = false;
        this.currentExercise = 'flexiones';
        this.processingInterval = null;
        this.canvas = null;
        this.context = null;
        
        // Session tracking
        this.isWorkoutActive = false;
        this.workoutStartTime = null;
        this.totalReps = 0;
        this.qualityScores = [];
        
        this.init();
    }

    init() {
        console.log('Inicializando sistema de cámara simplificado...');
        this.setupEventListeners();
        this.createProcessingCanvas();
        this.loadSelectedExercise();
    }

    setupEventListeners() {
        // Botones de cámara
        const startBtn = document.getElementById('start-camera');
        const stopBtn = document.getElementById('stop-camera');
        
        if (startBtn) {
            startBtn.addEventListener('click', () => this.startCamera());
        }
        
        if (stopBtn) {
            stopBtn.addEventListener('click', () => this.stopCamera());
        }

        // Selección de ejercicios
        document.querySelectorAll('.exercise-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                this.selectExercise(e.target.dataset.exercise);
            });
        });

        // Controles de entrenamiento
        const startWorkout = document.getElementById('start-workout');
        const pauseWorkout = document.getElementById('pause-workout');
        const saveWorkout = document.getElementById('save-workout');
        const resetBtn = document.getElementById('reset-btn');
        
        if (startWorkout) {
            startWorkout.addEventListener('click', () => this.startWorkout());
        }
        
        if (pauseWorkout) {
            pauseWorkout.addEventListener('click', () => this.pauseWorkout());
        }
        
        if (saveWorkout) {
            saveWorkout.addEventListener('click', () => this.saveWorkout());
        }
        
        if (resetBtn) {
            resetBtn.addEventListener('click', () => this.resetWorkout());
        }
    }

    createProcessingCanvas() {
        // Canvas oculto para procesamiento de frames
        this.canvas = document.createElement('canvas');
        this.canvas.width = 640;
        this.canvas.height = 480;
        this.canvas.style.display = 'none';
        this.context = this.canvas.getContext('2d');
        document.body.appendChild(this.canvas);
        console.log('Canvas de procesamiento creado');
    }

    async startCamera() {
        try {
            console.log('Iniciando cámara...');
            // No mostrar mensajes persistentes en UI
            this.clearStatus();

            // Configuraciones progresivas (de mejor a básica)
            const configs = [
                // Configuración ideal
                {
                    video: {
                        width: { ideal: 640, min: 320 },
                        height: { ideal: 480, min: 240 },
                        frameRate: { ideal: 15, min: 10 },
                        facingMode: 'user'
                    },
                    audio: false
                },
                // Configuración media
                {
                    video: {
                        width: 640,
                        height: 480,
                        frameRate: 10
                    },
                    audio: false
                },
                // Configuración básica
                {
                    video: {
                        width: 320,
                        height: 240
                    },
                    audio: false
                },
                // Configuración mínima
                {
                    video: true,
                    audio: false
                }
            ];

            let cameraStarted = false;
            
            for (let i = 0; i < configs.length && !cameraStarted; i++) {
                try {
                    console.log(`Probando configuración ${i + 1}...`);
                    this.stream = await navigator.mediaDevices.getUserMedia(configs[i]);
                    cameraStarted = true;
                    console.log(`Cámara iniciada con configuración ${i + 1}`);
                } catch (error) {
                    console.warn(`Configuración ${i + 1} falló:`, error.message);
                    if (i === configs.length - 1) {
                        throw error;
                    }
                }
            }

            if (!cameraStarted) {
                throw new Error('No se pudo iniciar la cámara con ninguna configuración');
            }

            // Conectar stream al video element
            const videoElement = document.getElementById('camera-feed');
            if (videoElement) {
                videoElement.srcObject = this.stream;
                
                // Esperar a que el video esté listo
                await this.waitForVideoReady(videoElement);
                
                console.log('Video conectado y listo');
            }

            this.isActive = true;
            this.updateUI();
            this.startProcessing();
            // Solo mostrar mensaje temporal de éxito
            this.showTemporaryStatus('Cámara lista', 2000);

        } catch (error) {
            console.error('Error iniciando cámara:', error);
            this.handleCameraError(error);
        }
    }

    waitForVideoReady(videoElement) {
        return new Promise((resolve, reject) => {
            const timeout = setTimeout(() => {
                reject(new Error('Timeout esperando video'));
            }, 10000);

            videoElement.addEventListener('loadedmetadata', () => {
                clearTimeout(timeout);
                videoElement.play().then(resolve).catch(reject);
            }, { once: true });

            videoElement.addEventListener('error', (e) => {
                clearTimeout(timeout);
                reject(new Error('Error en elemento video: ' + e.message));
            }, { once: true });
        });
    }

    stopCamera() {
        console.log('Deteniendo cámara...');
        
        this.stopProcessing();
        
        if (this.stream) {
            this.stream.getTracks().forEach(track => {
                track.stop();
                console.log('Track detenido:', track.kind);
            });
            this.stream = null;
        }

        const videoElement = document.getElementById('camera-feed');
        if (videoElement) {
            videoElement.srcObject = null;
        }

        this.isActive = false;
        this.updateUI();
        // Solo limpiar estado sin mostrar mensaje
        this.clearStatus();
    }

    startProcessing() {
        if (this.processingInterval) {
            clearInterval(this.processingInterval);
        }

        // Procesar a 8 FPS para máxima estabilidad
        this.processingInterval = setInterval(() => {
            this.processFrame();
        }, 125); // 8 FPS
        
        console.log('Procesamiento iniciado a 8 FPS');
    }

    stopProcessing() {
        if (this.processingInterval) {
            clearInterval(this.processingInterval);
            this.processingInterval = null;
            console.log('Procesamiento detenido');
        }
    }

    async processFrame() {
        if (!this.isActive || !this.stream) return;

        try {
            const videoElement = document.getElementById('camera-feed');
            
            if (!videoElement || videoElement.videoWidth === 0) {
                return;
            }

            // Capturar frame
            this.canvas.width = videoElement.videoWidth;
            this.canvas.height = videoElement.videoHeight;
            this.context.drawImage(videoElement, 0, 0);

            // Convertir a blob para envío más eficiente
            this.canvas.toBlob(async (blob) => {
                if (blob) {
                    await this.sendFrameToBackend(blob);
                }
            }, 'image/jpeg', 0.8);

        } catch (error) {
            console.error('Error procesando frame:', error);
        }
    }

    async sendFrameToBackend(blob) {
        try {
            const formData = new FormData();
            formData.append('frame', blob, 'frame.jpg');
            formData.append('exercise_type', this.currentExercise);

            const response = await fetch('/api/process_frame', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }

            const result = await response.json();
            this.updateDisplay(result);

        } catch (error) {
            console.error('Error enviando frame:', error);
        }
    }

    updateDisplay(data) {
        if (!data) return;

        // Actualizar contador si hay entrenamiento activo
        if (this.isWorkoutActive && data.count !== undefined) {
            this.totalReps = Math.max(this.totalReps, data.count);
        }
        
        // Guardar calidad si está disponible
        if (this.isWorkoutActive && data.quality_score !== undefined) {
            this.qualityScores.push(data.quality_score);
        }

        this.updateDisplayValues(
            data.count || 0,
            data.quality_score || 0,
            data.stage || 'Ready',
            data.feedback || ''
        );

        // Mostrar imagen anotada si está disponible
        if (data.annotated_image) {
            this.displayAnnotatedImage(data.annotated_image);
        }
    }
    
    updateDisplayValues(count, quality, stage, feedback) {
        // Actualizar contador
        const counter = document.getElementById('rep-counter');
        if (counter) {
            counter.textContent = this.isWorkoutActive ? this.totalReps : count;
        }

        // Actualizar calidad
        const qualityEl = document.getElementById('quality-score');
        if (qualityEl) {
            qualityEl.textContent = quality;
        }

        // Actualizar stage
        const stageEl = document.getElementById('exercise-stage');
        if (stageEl) {
            stageEl.textContent = stage;
        }

        // Actualizar feedback
        const feedbackEl = document.getElementById('feedback-text');
        if (feedbackEl && feedback) {
            feedbackEl.textContent = feedback;
        }
    }

    displayAnnotatedImage(base64Image) {
        const canvas = document.getElementById('pose-canvas');
        if (!canvas) return;

        const img = new Image();
        img.onload = () => {
            const ctx = canvas.getContext('2d');
            canvas.width = img.width;
            canvas.height = img.height;
            ctx.drawImage(img, 0, 0);
        };
        img.src = 'data:image/jpeg;base64,' + base64Image;
    }

    selectExercise(exercise) {
        this.currentExercise = exercise;
        
        // Actualizar UI
        document.querySelectorAll('.exercise-btn').forEach(btn => {
            btn.classList.remove('active');
        });
        
        const btn = document.querySelector(`[data-exercise="${exercise}"]`);
        if (btn) {
            btn.classList.add('active');
        }

        // Actualizar título
        const title = document.getElementById('current-exercise');
        if (title) {
            title.textContent = exercise.charAt(0).toUpperCase() + exercise.slice(1);
        }

        console.log('Ejercicio seleccionado:', exercise);
    }

    loadSelectedExercise() {
        const saved = localStorage.getItem('selectedExercise');
        if (saved) {
            this.selectExercise(saved);
        }
    }

    startWorkout() {
        if (!this.isActive) {
            this.showTemporaryStatus('Inicia la cámara primero', 3000);
            return;
        }

        if (!this.currentExercise) {
            this.showTemporaryStatus('Selecciona un ejercicio primero', 3000);
            return;
        }

        // Iniciar sesión de entrenamiento
        this.isWorkoutActive = true;
        this.workoutStartTime = new Date();
        this.totalReps = 0;
        this.qualityScores = [];
        
        // Actualizar UI
        this.updateWorkoutButtons();
        this.showTemporaryStatus('Entrenamiento iniciado', 2000);
        console.log('Entrenamiento iniciado:', this.currentExercise);
    }
    
    pauseWorkout() {
        this.isWorkoutActive = false;
        this.updateWorkoutButtons();
        this.showTemporaryStatus('Entrenamiento pausado', 2000);
        console.log('Entrenamiento pausado');
    }
    
    async saveWorkout() {
        if (!this.workoutStartTime) {
            this.showTemporaryStatus('No hay entrenamiento para guardar', 3000);
            return;
        }
        
        try {
            const duration = Math.floor((new Date() - this.workoutStartTime) / 1000);
            const avgQuality = this.qualityScores.length > 0 
                ? this.qualityScores.reduce((a, b) => a + b, 0) / this.qualityScores.length 
                : 0;
            
            const workoutData = {
                exercise_type: this.currentExercise,
                repetitions: this.totalReps,
                duration: duration,
                quality_score: Math.round(avgQuality * 100) / 100
            };
            
            const response = await fetch('/api/save_workout', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(workoutData)
            });
            
            if (response.ok) {
                this.showTemporaryStatus('Entrenamiento guardado', 3000);
                this.resetWorkout();
            } else {
                this.showTemporaryStatus('Error guardando entrenamiento', 3000);
            }
            
        } catch (error) {
            console.error('Error guardando:', error);
            this.showTemporaryStatus('Error guardando entrenamiento', 3000);
        }
    }
    
    resetWorkout() {
        this.isWorkoutActive = false;
        this.workoutStartTime = null;
        this.totalReps = 0;
        this.qualityScores = [];
        
        // Reset UI
        this.updateWorkoutButtons();
        this.updateDisplayValues(0, 0, 'Ready', '');
        this.showTemporaryStatus('Entrenamiento reiniciado', 2000);
    }
    
    updateWorkoutButtons() {
        const startBtn = document.getElementById('start-workout');
        const pauseBtn = document.getElementById('pause-workout');
        const saveBtn = document.getElementById('save-workout');
        
        if (this.isWorkoutActive) {
            if (startBtn) startBtn.style.display = 'none';
            if (pauseBtn) pauseBtn.style.display = 'inline-flex';
            if (saveBtn) saveBtn.style.display = 'none';
        } else if (this.workoutStartTime) {
            // Entrenamiento pausado - mostrar opciones
            if (startBtn) startBtn.style.display = 'inline-flex';
            if (pauseBtn) pauseBtn.style.display = 'none';
            if (saveBtn) saveBtn.style.display = 'inline-flex';
        } else {
            // Estado inicial
            if (startBtn) startBtn.style.display = 'inline-flex';
            if (pauseBtn) pauseBtn.style.display = 'none';
            if (saveBtn) saveBtn.style.display = 'none';
        }
    }

    updateUI() {
        const startBtn = document.getElementById('start-camera');
        const stopBtn = document.getElementById('stop-camera');

        if (this.isActive) {
            if (startBtn) startBtn.style.display = 'none';
            if (stopBtn) stopBtn.style.display = 'inline-flex';
        } else {
            if (startBtn) startBtn.style.display = 'inline-flex';
            if (stopBtn) stopBtn.style.display = 'none';
        }
    }

    showStatus(message) {
        const statusElement = document.querySelector('#pose-status span');
        if (statusElement) {
            statusElement.textContent = message;
        }
        console.log('Status:', message);
    }

    showTemporaryStatus(message, duration = 3000) {
        this.showStatus(message);
        setTimeout(() => this.clearStatus(), duration);
    }

    clearStatus() {
        const statusElement = document.querySelector('#pose-status span');
        if (statusElement) {
            statusElement.textContent = 'Looking for pose...';
        }
    }

    hideStatus() {
        const statusElement = document.querySelector('#pose-status span');
        if (statusElement) {
            statusElement.textContent = 'Looking for pose...';
        }
    }

    handleCameraError(error) {
        let message = 'Error desconocido';
        
        if (error.name === 'NotAllowedError') {
            message = 'Permisos denegados. Recarga y permite el acceso.';
        } else if (error.name === 'NotFoundError') {
            message = 'No se encontró cámara. Verifica conexión.';
        } else if (error.name === 'NotReadableError') {
            message = 'Cámara ocupada. Cierra otras aplicaciones.';
        } else if (error.name === 'OverconstrainedError') {
            message = 'Configuración no soportada. Intentando otra...';
        } else {
            message = `Error: ${error.message}`;
        }
        
        this.showTemporaryStatus(message, 5000);
        console.error('Camera Error:', error);
    }
}

// Inicializar cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', () => {
    console.log('Inicializando gestor de cámara...');
    window.cameraManager = new SimpleCameraManager();
});
