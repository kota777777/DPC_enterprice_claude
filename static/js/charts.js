/* DPC Enterprise Chart Utilities */

const DPCCharts = {
    defaultLayout: {
        font: { family: 'Segoe UI, Hiragino Kaku Gothic Pro, Meiryo, sans-serif', size: 12 },
        paper_bgcolor: 'rgba(0,0,0,0)',
        plot_bgcolor: 'rgba(0,0,0,0)',
        margin: { l: 60, r: 30, t: 50, b: 60 },
        legend: { orientation: 'h', y: -0.2 },
        hoverlabel: { bgcolor: '#fff', bordercolor: '#333', font: { size: 12 } }
    },

    defaultConfig: {
        responsive: true,
        displayModeBar: true,
        modeBarButtonsToRemove: ['lasso2d', 'select2d'],
        locale: 'ja'
    },

    colors: [
        '#2196F3', '#F44336', '#4CAF50', '#FF9800', '#9C27B0',
        '#00BCD4', '#FF5722', '#8BC34A', '#FFC107', '#3F51B5'
    ],

    renderBoxplot(containerId, data, layout = {}) {
        const traces = data.map((d, i) => ({
            type: 'box',
            name: d.name,
            y: d.values,
            marker: { color: this.colors[i % this.colors.length] },
            boxpoints: 'outliers'
        }));
        Plotly.newPlot(containerId, traces, { ...this.defaultLayout, ...layout }, this.defaultConfig);
    },

    renderLine(containerId, data, layout = {}) {
        const traces = data.map((d, i) => ({
            type: 'scatter',
            mode: 'lines+markers',
            name: d.name,
            x: d.x,
            y: d.y,
            line: { color: this.colors[i % this.colors.length], width: 2 },
            marker: { size: 6 }
        }));
        Plotly.newPlot(containerId, traces, { ...this.defaultLayout, ...layout }, this.defaultConfig);
    },

    renderBar(containerId, data, layout = {}) {
        const traces = data.map((d, i) => ({
            type: 'bar',
            name: d.name,
            x: d.x,
            y: d.y,
            marker: { color: this.colors[i % this.colors.length] }
        }));
        Plotly.newPlot(containerId, traces, { ...this.defaultLayout, ...layout }, this.defaultConfig);
    },

    renderStackedBar(containerId, data, layout = {}) {
        const traces = data.map((d, i) => ({
            type: 'bar',
            name: d.name,
            x: d.x,
            y: d.y,
            marker: { color: this.colors[i % this.colors.length] }
        }));
        Plotly.newPlot(containerId, traces,
            { ...this.defaultLayout, barmode: 'stack', ...layout },
            this.defaultConfig
        );
    },

    showLoading(containerId) {
        const el = document.getElementById(containerId);
        if (el) el.innerHTML = '<div class="d-flex justify-content-center align-items-center h-100"><div class="spinner-border text-primary" role="status"></div></div>';
    },

    async fetchAndRender(url, containerId, renderFn, layoutOverrides = {}) {
        this.showLoading(containerId);
        try {
            const resp = await fetch(url, { credentials: 'same-origin' });
            if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
            const data = await resp.json();
            renderFn(containerId, data, layoutOverrides);
        } catch (e) {
            document.getElementById(containerId).innerHTML =
                `<div class="alert alert-danger m-3">データ読み込みエラー: ${e.message}</div>`;
        }
    }
};
