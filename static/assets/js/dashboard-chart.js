const dashboardData = JSON.parse(
    document.getElementById('dashboard-data').textContent
);

const clusterLabels = dashboardData.clusterLabels || [];
const clusterCounts = dashboardData.clusterCounts || [];
const clusterColors = dashboardData.clusterColors || [];

const genderLabels = dashboardData.genderLabels || [];
const genderCounts = dashboardData.genderCounts || [];

const angkatanLabels = dashboardData.angkatanLabels || [];
const angkatanCounts = dashboardData.angkatanCounts || [];


// ======================================
// PIE CHART CLUSTER
// ======================================

if (document.getElementById('clusterPieChart')) {

    new Chart(document.getElementById('clusterPieChart'), {

        type: 'pie',

        data: {
            labels: clusterLabels,

            datasets: [{
                data: clusterCounts,
                backgroundColor: clusterColors
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {

                legend: {
                    position: 'top'
                },

                tooltip: {
                    callbacks: {

                        label: function(context) {

                            let total = context.dataset.data.reduce(
                                (a, b) => a + b,
                                0
                            );

                            let value = context.raw;

                            let percent = (
                                (value / total) * 100
                            ).toFixed(1);

                            return `${value} mahasiswa (${percent}%)`;
                        }
                    }
                }
            }
        }
    });
}


// ======================================
// BAR CHART CLUSTER
// ======================================

if (document.getElementById('clusterBarChart')) {

    new Chart(document.getElementById('clusterBarChart'), {

        type: 'bar',

        data: {

            labels: clusterLabels,

            datasets: [{
                label: 'Jumlah Mahasiswa',
                data: clusterCounts,
                backgroundColor: clusterColors,
                borderRadius: 6
            }]
        },

        options: {

            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    display: false
                }
            },

            scales: {
                y: {
                    beginAtZero: true
                }
            }
        }
    });
}


// ======================================
// GENDER CHART
// ======================================

if (document.getElementById('genderDoughnutChart')) {

    new Chart(document.getElementById('genderDoughnutChart'), {

        type: 'doughnut',

        data: {

            labels: genderLabels,

            datasets: [{
                data: genderCounts,
                backgroundColor: [
                    '#4e73df',
                    '#facc15'
                ]
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false
        }
    });
}


// ======================================
// ANGKATAN CHART
// ======================================

const paletteColors = [
    '#3b82f6', // biru
    '#22c55e', // hijau
    '#facc15', // kuning
    '#f97316', // oranye
    '#dc2626', // merah
    '#8b5cf6', // ungu
    '#06b6d4', // cyan
    '#ec4899'  // pink
];

const canvas = document.getElementById('angkatanBarChart');

if (canvas) {

    const angkatanColors = angkatanLabels.map(
        (_, index) => paletteColors[index % paletteColors.length]
    );

    new Chart(canvas, {
        type: 'bar',

        data: {
            labels: angkatanLabels,

            datasets: [{
                label: 'Angkatan',
                data: angkatanCounts,
                backgroundColor: angkatanColors,
                borderRadius: 6
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return `${context.raw} mahasiswa`;
                        }
                    }
                }
            },

            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        precision: 0
                    },
                    title: {
                        display: true,
                        text: 'Jumlah Mahasiswa'
                    }
                },

                x: {
                    title: {
                        display: true,
                        text: 'Angkatan'
                    }
                }
            }
        }
    });
}