document.addEventListener('DOMContentLoaded', function() {
    const navbar = document.querySelector('.navbar');
    const darkModeToggle = document.getElementById('darkModeToggle');
    const imageInput = document.getElementById('imageInput');
    const preview = document.getElementById('preview');
    const imagePreviewBox = document.getElementById('imagePreview');
    const statsSection = document.querySelector('.stats-container');

    function setDarkMode(active) {
        document.body.classList.toggle('dark-mode', active);
        localStorage.setItem('darkMode', active);
    }

    function animateCounter(elementId, targetValue, duration = 2000) {
        const element = document.getElementById(elementId);
        if (!element) {
            return;
        }

        let currentValue = 0;
        const increment = targetValue / (duration / 16);

        const interval = setInterval(() => {
            currentValue += increment;
            if (currentValue >= targetValue) {
                element.textContent = targetValue;
                clearInterval(interval);
            } else {
                element.textContent = Math.floor(currentValue);
            }
        }, 16);
    }

    function runStatsAnimation() {
        if (!statsSection || statsSection.dataset.animated) {
            return;
        }

        const rect = statsSection.getBoundingClientRect();
        if (rect.top < window.innerHeight) {
            statsSection.dataset.animated = 'true';
            animateCounter('stat1', 1000);
            animateCounter('stat2', 95);
            animateCounter('stat3', 500);
            animateCounter('stat4', 10000);
        }
    }

    function initComparisonChart() {
        const chartEl = document.getElementById('comparisonChart');
        if (!chartEl || typeof Chart === 'undefined') {
            return;
        }

        new Chart(chartEl.getContext('2d'), {
            type: 'radar',
            data: {
                labels: ['Calories', 'Protein', 'Carbs', 'Fat', 'Fiber'],
                datasets: [{
                        label: 'Pizza',
                        data: [280, 12, 36, 10, 2],
                        borderColor: '#2E7D32',
                        backgroundColor: 'rgba(46, 125, 50, 0.12)',
                        pointBackgroundColor: '#2E7D32',
                        pointBorderColor: '#fff',
                        pointHoverBackgroundColor: '#fff',
                        pointHoverBorderColor: '#2E7D32'
                    },
                    {
                        label: 'Salad',
                        data: [150, 8, 12, 5, 4],
                        borderColor: '#FF9800',
                        backgroundColor: 'rgba(255, 152, 0, 0.12)',
                        pointBackgroundColor: '#FF9800',
                        pointBorderColor: '#fff',
                        pointHoverBackgroundColor: '#fff',
                        pointHoverBorderColor: '#FF9800'
                    }
                ]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: 'top'
                    }
                },
                scales: {
                    r: {
                        beginAtZero: true,
                        max: 300
                    }
                }
            }
        });
    }

    function initAdminCharts() {
        const activityCanvas = document.getElementById('activityChart');
        const foodCanvas = document.getElementById('foodDistributionChart');
        if (typeof Chart === 'undefined') {
            return;
        }

        if (activityCanvas) {
            new Chart(activityCanvas.getContext('2d'), {
                type: 'line',
                data: {
                    labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
                    datasets: [{
                        label: 'Daily Detections',
                        data: [120, 150, 170, 160, 180, 210, 230],
                        borderColor: '#2E7D32',
                        backgroundColor: 'rgba(46, 125, 50, 0.15)',
                        fill: true,
                        tension: 0.35
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            display: false
                        }
                    },
                    scales: {
                        x: {
                            grid: {
                                display: false
                            }
                        },
                        y: {
                            beginAtZero: true
                        }
                    }
                }
            });
        }

        if (foodCanvas) {
            new Chart(foodCanvas.getContext('2d'), {
                type: 'doughnut',
                data: {
                    labels: ['Pizza', 'Salad', 'Burger', 'Ice Cream', 'Fried Rice'],
                    datasets: [{
                        data: [30, 22, 18, 15, 15],
                        backgroundColor: ['#2E7D32', '#66BB6A', '#FFB300', '#FF7043', '#29B6F6']
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            position: 'bottom'
                        }
                    }
                }
            });
        }
    }

    function updateImagePreview(file) {
        if (!file || !preview || !imagePreviewBox) {
            return;
        }

        const reader = new FileReader();
        reader.onload = function(event) {
            preview.src = event.target.result;
            imagePreviewBox.style.display = 'block';
        };
        reader.readAsDataURL(file);
    }

    function updatePasswordStrength() {
        const password = document.getElementById('password');
        const strengthMeter = document.getElementById('strengthMeter');
        const strengthFill = document.getElementById('strengthFill');
        const strengthText = document.getElementById('strengthText');
        if (!password || !strengthMeter || !strengthFill || !strengthText) {
            return;
        }

        password.addEventListener('input', function() {
            const value = this.value;
            if (!value) {
                strengthMeter.style.display = 'none';
                return;
            }

            strengthMeter.style.display = 'block';
            let strength = 0;
            if (value.length >= 8) strength += 25;
            if (/[a-z]/.test(value)) strength += 25;
            if (/[A-Z]/.test(value)) strength += 25;
            if (/[0-9]/.test(value)) strength += 25;

            strengthFill.style.width = `${strength}%`;
            if (strength <= 25) {
                strengthFill.style.background = '#FF6B6B';
                strengthText.textContent = 'Weak';
            } else if (strength <= 50) {
                strengthFill.style.background = '#FFA502';
                strengthText.textContent = 'Fair';
            } else if (strength <= 75) {
                strengthFill.style.background = '#FFD93D';
                strengthText.textContent = 'Good';
            } else {
                strengthFill.style.background = '#2E7D32';
                strengthText.textContent = 'Strong';
            }
        });
    }

    // Dark mode persistence
    const storedDarkMode = localStorage.getItem('darkMode');
    if (storedDarkMode === 'true') {
        setDarkMode(true);
    }

    if (darkModeToggle) {
        darkModeToggle.addEventListener('click', function() {
            setDarkMode(!document.body.classList.contains('dark-mode'));
        });
    }

    if (imageInput) {
        imageInput.addEventListener('change', function() {
            const file = this.files[0];
            updateImagePreview(file);
        });
    }

    window.addEventListener('scroll', function() {
        if (navbar) {
            if (window.scrollY > 50) {
                navbar.classList.add('scrolled');
            } else {
                navbar.classList.remove('scrolled');
            }
        }
        runStatsAnimation();
    });

    AOS.init({
        duration: 800,
        easing: 'ease-out-cubic',
        once: true
    });

    initComparisonChart();
    initAdminCharts();
    updatePasswordStrength();
    runStatsAnimation();
});