// Nutrikinesis - App principal
class NutrikinesisApp {
    constructor() {
        this.init();
    }

    init() {
        console.log('Inicializando Nutrikinesis App...');
        this.loadStats();
        this.loadWorkoutHistory();
        this.setupEventListeners();
    }

    setupEventListeners() {
        // Eventos para navegación de ejercicios
        document.querySelectorAll('.exercise-card').forEach(card => {
            card.addEventListener('click', (e) => {
                const exercise = e.currentTarget.dataset.exercise;
                if (exercise) {
                    localStorage.setItem('selectedExercise', exercise);
                    window.location.href = '/workout';
                }
            });
        });

        // Refrescar datos cada 5 segundos si estamos en dashboard
        if (window.location.pathname === '/') {
            setInterval(() => {
                this.loadStats();
            }, 5000);
        }
    }

    async loadStats() {
        try {
            const response = await fetch('/api/stats');
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            
            const data = await response.json();
            this.updateStatsDisplay(data);
            
        } catch (error) {
            console.error('Error cargando estadísticas:', error);
            // Mostrar valores por defecto en caso de error
            this.updateStatsDisplay({
                today_workouts: 0,
                today_reps: 0,
                avg_quality: 0,
                total_time: 0
            });
        }
    }

    updateStatsDisplay(stats) {
        const elements = {
            'today-workouts': stats.today_workouts || 0,
            'today-reps': stats.today_reps || 0,
            'avg-quality': stats.avg_quality || 0,
            'total-time': stats.total_time || 0
        };

        Object.entries(elements).forEach(([id, value]) => {
            const element = document.getElementById(id);
            if (element) {
                element.textContent = value;
            }
        });
    }

    async loadWorkoutHistory() {
        const historyContainer = document.getElementById('workout-history');
        if (!historyContainer) {
            console.log('No se encontró contenedor de historial');
            return;
        }

        try {
            console.log('Cargando historial de entrenamientos...');
            
            // Mostrar loading
            historyContainer.innerHTML = `
                <div class="loading">
                    <i class="fas fa-spinner fa-spin"></i>
                    Cargando entrenamientos...
                </div>
            `;

            const response = await fetch('/api/workout_history');
            console.log('Respuesta recibida:', response.status);
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }
            
            const data = await response.json();
            console.log('Datos del historial:', data);
            
            if (data.workouts && data.workouts.length > 0) {
                console.log(`Mostrando ${data.workouts.length} entrenamientos`);
                this.displayWorkoutHistory(data.workouts);
            } else {
                console.log('No hay entrenamientos para mostrar');
                this.displayNoWorkouts();
            }
            
        } catch (error) {
            console.error('Error cargando historial:', error);
            this.displayErrorHistory(error.message);
        }
    }

    displayWorkoutHistory(workouts) {
        const historyContainer = document.getElementById('workout-history');
        if (!historyContainer) return;

        let html = '';
        
        workouts.forEach(workout => {
            const date = new Date(workout.timestamp).toLocaleDateString('es-ES');
            const time = new Date(workout.timestamp).toLocaleTimeString('es-ES', {
                hour: '2-digit',
                minute: '2-digit'
            });
            
            const exerciseNames = {
                'flexiones': 'Flexiones',
                'sentadillas': 'Sentadillas', 
                'dominadas': 'Dominadas'
            };
            
            const exerciseName = exerciseNames[workout.exercise_type] || workout.exercise_type;
            const duration = this.formatDuration(workout.duration);
            
            html += `
                <div class="workout-item">
                    <div class="workout-header">
                        <div class="workout-exercise">
                            <i class="fas fa-dumbbell"></i>
                            <span>${exerciseName}</span>
                        </div>
                        <div class="workout-date">
                            ${date} ${time}
                        </div>
                    </div>
                    <div class="workout-stats">
                        <div class="stat">
                            <span class="stat-label">Repeticiones:</span>
                            <span class="stat-value">${workout.repetitions}</span>
                        </div>
                        <div class="stat">
                            <span class="stat-label">Duración:</span>
                            <span class="stat-value">${duration}</span>
                        </div>
                        <div class="stat">
                            <span class="stat-label">Calidad:</span>
                            <span class="stat-value">${workout.quality_score}%</span>
                        </div>
                    </div>
                </div>
            `;
        });

        historyContainer.innerHTML = html;
    }

    displayNoWorkouts() {
        const historyContainer = document.getElementById('workout-history');
        if (!historyContainer) return;

        historyContainer.innerHTML = `
            <div class="no-workouts">
                <i class="fas fa-info-circle"></i>
                <p>No hay entrenamientos registrados aún.</p>
                <p>¡Comienza tu primer entrenamiento!</p>
                <a href="/workout" class="btn btn-primary">
                    <i class="fas fa-play"></i>
                    Empezar Ahora
                </a>
            </div>
        `;
    }

    displayErrorHistory(error) {
        const historyContainer = document.getElementById('workout-history');
        if (!historyContainer) return;

        historyContainer.innerHTML = `
            <div class="error-state">
                <i class="fas fa-exclamation-triangle"></i>
                <p>Error cargando entrenamientos</p>
                <p class="error-detail">${error}</p>
                <button class="btn btn-secondary" onclick="app.loadWorkoutHistory()">
                    <i class="fas fa-refresh"></i>
                    Reintentar
                </button>
            </div>
        `;
    }

    formatDuration(seconds) {
        if (!seconds) return '0s';
        
        const minutes = Math.floor(seconds / 60);
        const remainingSeconds = seconds % 60;
        
        if (minutes > 0) {
            return `${minutes}m ${remainingSeconds}s`;
        } else {
            return `${remainingSeconds}s`;
        }
    }
}

// Inicializar la aplicación cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', () => {
    console.log('Inicializando aplicación...');
    window.app = new NutrikinesisApp();
});
