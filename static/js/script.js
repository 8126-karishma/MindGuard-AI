(function () {
    'use strict';

    document.addEventListener('DOMContentLoaded', function () {

        // ============================================================
        // SIDEBAR
        // ============================================================

        const sidebar = document.getElementById('sidebar');
        const overlay = document.getElementById('sidebarOverlay');
        const toggleBtn = document.getElementById('sidebarToggle');
        const closeBtn = document.getElementById('sidebarClose');

        function openSidebar() {
            if (sidebar) {
                sidebar.classList.add('open');
            }

            if (overlay) {
                overlay.classList.add('show');
            }
        }

        function closeSidebar() {
            if (sidebar) {
                sidebar.classList.remove('open');
            }

            if (overlay) {
                overlay.classList.remove('show');
            }
        }

        if (toggleBtn) {
            toggleBtn.addEventListener('click', openSidebar);
        }

        if (closeBtn) {
            closeBtn.addEventListener('click', closeSidebar);
        }

        if (overlay) {
            overlay.addEventListener('click', closeSidebar);
        }


        // ============================================================
        // THEME TOGGLE
        // ============================================================

        const themeToggle =
            document.getElementById('themeToggle');

        const themeIcon =
            document.getElementById('themeIcon');

        const html =
            document.documentElement;

        function updateThemeIcon(theme) {

            if (!themeIcon) {
                return;
            }

            themeIcon.className =
                theme === 'dark'
                    ? 'bi bi-sun-fill'
                    : 'bi bi-moon-fill';
        }

        const savedTheme =
            localStorage.getItem('mhms-theme') || 'light';

        html.setAttribute(
            'data-theme',
            savedTheme
        );

        updateThemeIcon(savedTheme);

        if (themeToggle) {

            themeToggle.addEventListener(
                'click',
                function () {

                    const currentTheme =
                        html.getAttribute('data-theme');

                    const nextTheme =
                        currentTheme === 'dark'
                            ? 'light'
                            : 'dark';

                    html.setAttribute(
                        'data-theme',
                        nextTheme
                    );

                    localStorage.setItem(
                        'mhms-theme',
                        nextTheme
                    );

                    updateThemeIcon(nextTheme);
                }
            );
        }


        // ============================================================
        // CHART FUNCTIONS
        // ============================================================

        window.MHMS = {

            createBarChart: function (
                canvasId,
                labels,
                data,
                colors
            ) {

                const canvas =
                    document.getElementById(canvasId);

                if (
                    !canvas ||
                    typeof Chart === 'undefined'
                ) {
                    return null;
                }

                return new Chart(canvas, {

                    type: 'bar',

                    data: {
                        labels: labels,

                        datasets: [{
                            label: 'Count',
                            data: data,
                            backgroundColor:
                                colors || '#4f46e5',
                            borderRadius: 6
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
                            y: {
                                beginAtZero: true,

                                ticks: {
                                    stepSize: 1
                                }
                            }
                        }
                    }
                });
            },


            createDoughnutChart: function (
                canvasId,
                labels,
                data,
                colors
            ) {

                const canvas =
                    document.getElementById(canvasId);

                if (
                    !canvas ||
                    typeof Chart === 'undefined'
                ) {
                    return null;
                }

                return new Chart(canvas, {

                    type: 'doughnut',

                    data: {
                        labels: labels,

                        datasets: [{
                            data: data,
                            backgroundColor: colors,
                            borderWidth: 0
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
            },


            createLineChart: function (
                canvasId,
                labels,
                datasets
            ) {

                const canvas =
                    document.getElementById(canvasId);

                if (
                    !canvas ||
                    typeof Chart === 'undefined'
                ) {
                    return null;
                }

                return new Chart(canvas, {

                    type: 'line',

                    data: {
                        labels: labels,
                        datasets: datasets
                    },

                    options: {
                        responsive: true,

                        plugins: {
                            legend: {
                                position: 'bottom'
                            }
                        },

                        scales: {
                            y: {
                                beginAtZero: true,
                                max: 1
                            }
                        }
                    }
                });
            },


            // ========================================================
            // EMOTION COLORS
            // ========================================================

            emotionColors: {

                happy: '#28a745',
                excited: '#17a2b8',
                neutral: '#6c757d',
                sad: '#6610f2',
                anxiety: '#fd7e14',
                stress: '#dc3545',
                angry: '#721c24'
            },


            // ========================================================
            // SPEECH RECORDER
            // ========================================================

            initSpeechRecorder: function (options) {

                options = options || {};

                const recordBtn =
                    document.getElementById(
                        options.recordBtnId ||
                        'recordBtn'
                    );

                const stopBtn =
                    document.getElementById(
                        options.stopBtnId ||
                        'stopBtn'
                    );

                const statusEl =
                    document.getElementById(
                        options.statusId ||
                        'recorderStatus'
                    );

                const durationInput =
                    document.getElementById(
                        options.durationId ||
                        'durationInput'
                    );

                const fileInput =
                    document.getElementById(
                        options.fileInputId ||
                        'audioFile'
                    );

                if (
                    !recordBtn ||
                    !navigator.mediaDevices ||
                    !navigator.mediaDevices.getUserMedia
                ) {
                    return;
                }

                let mediaRecorder = null;
                let chunks = [];
                let startTime = null;

                recordBtn.addEventListener(
                    'click',
                    async function () {

                        try {

                            const stream =
                                await navigator.mediaDevices
                                    .getUserMedia({
                                        audio: true
                                    });

                            chunks = [];

                            mediaRecorder =
                                new MediaRecorder(stream);

                            startTime = Date.now();


                            mediaRecorder.ondataavailable =
                                function (event) {

                                    if (
                                        event.data &&
                                        event.data.size > 0
                                    ) {

                                        chunks.push(
                                            event.data
                                        );
                                    }
                                };


                            mediaRecorder.onstop =
                                function () {

                                    const blob =
                                        new Blob(
                                            chunks,
                                            {
                                                type:
                                                    'audio/webm'
                                            }
                                        );


                                    const file =
                                        new File(
                                            [blob],
                                            'recording.webm',
                                            {
                                                type:
                                                    'audio/webm'
                                            }
                                        );


                                    if (fileInput) {

                                        try {

                                            const dataTransfer =
                                                new DataTransfer();

                                            dataTransfer.items.add(
                                                file
                                            );

                                            fileInput.files =
                                                dataTransfer.files;

                                        } catch (error) {

                                            console.error(
                                                'Unable to attach recording:',
                                                error
                                            );
                                        }
                                    }


                                    if (durationInput) {

                                        const duration =
                                            (
                                                (
                                                    Date.now() -
                                                    startTime
                                                ) / 1000
                                            ).toFixed(1);

                                        durationInput.value =
                                            duration;
                                    }


                                    stream
                                        .getTracks()
                                        .forEach(
                                            function (track) {
                                                track.stop();
                                            }
                                        );


                                    if (statusEl) {

                                        statusEl.textContent =
                                            'Recording saved. Submit to analyze.';
                                    }


                                    recordBtn.classList.remove(
                                        'recording'
                                    );
                                };


                            mediaRecorder.start();

                            recordBtn.classList.add(
                                'recording'
                            );


                            if (statusEl) {

                                statusEl.textContent =
                                    'Recording... Click Stop when done.';
                            }


                            if (stopBtn) {
                                stopBtn.disabled = false;
                            }

                        } catch (error) {

                            console.error(
                                'Microphone error:',
                                error
                            );

                            if (statusEl) {

                                statusEl.textContent =
                                    'Microphone access denied or unavailable.';
                            }

                            if (stopBtn) {
                                stopBtn.disabled = true;
                            }
                        }
                    }
                );


                if (stopBtn) {

                    stopBtn.addEventListener(
                        'click',
                        function () {

                            if (
                                mediaRecorder &&
                                mediaRecorder.state !==
                                    'inactive'
                            ) {

                                mediaRecorder.stop();

                                stopBtn.disabled = true;
                            }
                        }
                    );
                }
            },


            // ========================================================
            // MARK ALERT AS READ
            // ========================================================

            markAlertRead: function (alertId) {

                if (
                    alertId === undefined ||
                    alertId === null
                ) {
                    return;
                }

                fetch(
                    '/alerts/mark-read/' +
                    encodeURIComponent(alertId),
                    {
                        method: 'POST',
                        headers: {
                            'Accept':
                                'application/json'
                        }
                    }
                )

                    .then(function (response) {

                        if (!response.ok) {

                            throw new Error(
                                'Unable to mark alert as read.'
                            );
                        }

                        return response.json();
                    })

                    .then(function () {

                        const row =
                            document.getElementById(
                                'alert-' + alertId
                            );

                        if (row) {

                            row.classList.add(
                                'table-secondary'
                            );
                        }
                    })

                    .catch(function (error) {

                        console.error(
                            'Alert error:',
                            error
                        );
                    });
            }
        };


        // ============================================================
        // WELLNESS PROGRESS
        // ============================================================

        const wellnessProgress =
            document.getElementById(
                'wellnessProgress'
            );

        if (wellnessProgress) {

            const wellnessScore =
                Number(
                    wellnessProgress.getAttribute(
                        'aria-valuenow'
                    )
                ) || 0;


            const safeScore =
                Math.min(
                    Math.max(
                        wellnessScore,
                        0
                    ),
                    100
                );


            wellnessProgress.style.width =
                safeScore + '%';


            wellnessProgress.setAttribute(
                'aria-valuenow',
                safeScore
            );
        }


        // ============================================================
        // FEATURE PROGRESS
        // ============================================================

        document
            .querySelectorAll('.feature-progress')
            .forEach(function (bar) {

                let value =
                    Number(
                        bar.dataset.value
                    ) || 0;


                value =
                    Math.min(
                        Math.max(
                            value,
                            0
                        ),
                        100
                    );


                bar.style.width =
                    value + '%';
            });

    });

})();