// ChainLytics Frontend Application
class ChainLyticsApp {
    constructor() {
        this.queryHistory = JSON.parse(localStorage.getItem('queryHistory') || '[]');
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.loadDatabaseStatus();
        this.loadDatabaseSchema();
        this.renderQueryHistory();
    }

    setupEventListeners() {
        // Query submission
        document.getElementById('submit-query').addEventListener('click', () => this.submitQuery());
        document.getElementById('query-input').addEventListener('keydown', (e) => {
            if (e.ctrlKey && e.key === 'Enter') {
                this.submitQuery();
            }
        });

        // Query suggestions
        document.querySelectorAll('.query-suggestion').forEach(button => {
            button.addEventListener('click', () => {
                const query = button.getAttribute('data-query');
                document.getElementById('query-input').value = query;
                this.submitQuery();
            });
        });

        // Copy SQL functionality
        document.getElementById('copy-sql').addEventListener('click', () => this.copySQLToClipboard());
    }

    async submitQuery() {
        const queryInput = document.getElementById('query-input');
        const query = queryInput.value.trim();

        if (!query) {
            this.showError('Please enter a query');
            return;
        }

        this.showLoading();
        this.setSubmitButtonLoading(true);

        try {
            const response = await fetch('/api/query', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ query: query })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || 'Query failed');
            }

            this.displayResults(data);
            this.updateSQL(data.sql_query, data.execution_time);
            this.addToHistory(query, data.result);

            // Store current data for export
            this.currentResultData = data.formatted_result;

        } catch (error) {
            this.showError(error.message);
        } finally {
            this.setSubmitButtonLoading(false);
        }
    }

    showLoading() {
        document.getElementById('welcome-message').classList.add('hidden');
        document.getElementById('results-content').classList.add('hidden');
        document.getElementById('error-message').classList.add('hidden');
        document.getElementById('loading-message').classList.remove('hidden');
    }

    displayResults(data) {
        document.getElementById('loading-message').classList.add('hidden');
        document.getElementById('error-message').classList.add('hidden');

        const resultsContent = document.getElementById('results-content');
        resultsContent.classList.remove('hidden');
        resultsContent.classList.add('fade-in');

        let resultHTML = '';

        // Check if we have formatted structured data
        if (data.formatted_result && data.formatted_result.type === 'table') {
            resultHTML = this.renderStructuredTable(data.formatted_result);
        } else if (this.isTabularData(data.result)) {
            resultHTML = this.formatAsTable(data.result);
        } else {
            resultHTML = `
                <div class="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-4">
                    <h4 class="font-medium text-blue-800 mb-2">Query Result:</h4>
                    <div class="text-blue-700 whitespace-pre-wrap">${this.escapeHtml(data.result)}</div>
                </div>
            `;
        }

        // Add export buttons
        resultHTML += `
            <div class="mt-4 flex space-x-2">
                <button onclick="app.exportResults('csv')" class="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 text-sm">
                    Export CSV
                </button>
                <button onclick="app.exportResults('json')" class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 text-sm">
                    Export JSON
                </button>
            </div>
        `;

        resultsContent.innerHTML = resultHTML;
    }

    isTabularData(result) {
        // Simple heuristic to detect if result might be tabular
        const lines = result.split('\n');
        return lines.length > 3 && (
            result.includes('|') ||
            result.includes('\t') ||
            (lines[0].includes(',') && lines[1].includes(','))
        );
    }

    formatAsTable(result) {
        const lines = result.split('\n').filter(line => line.trim());

        if (lines.length < 2) {
            return `<div class="text-gray-700 whitespace-pre-wrap">${this.escapeHtml(result)}</div>`;
        }

        // Try to parse as CSV or pipe-separated
        let separator = '|';
        if (result.includes(',') && !result.includes('|')) {
            separator = ',';
        } else if (result.includes('\t')) {
            separator = '\t';
        }

        const rows = lines.map(line =>
            line.split(separator).map(cell => cell.trim().replace(/^["']|["']$/g, ''))
        );

        if (rows.length < 2) {
            return `<div class="text-gray-700 whitespace-pre-wrap">${this.escapeHtml(result)}</div>`;
        }

        const headers = rows[0];
        const dataRows = rows.slice(1);

        let tableHTML = `
            <div class="overflow-x-auto">
                <table class="min-w-full bg-white border border-gray-300 rounded-lg">
                    <thead class="bg-gray-50">
                        <tr>
        `;

        headers.forEach(header => {
            tableHTML += `<th class="px-4 py-2 text-left text-sm font-medium text-gray-700 border-b">${this.escapeHtml(header)}</th>`;
        });

        tableHTML += `
                        </tr>
                    </thead>
                    <tbody>
        `;

        dataRows.forEach((row, index) => {
            const rowClass = index % 2 === 0 ? 'bg-white' : 'bg-gray-50';
            tableHTML += `<tr class="${rowClass} hover:bg-blue-50">`;

            row.forEach(cell => {
                tableHTML += `<td class="px-4 py-2 text-sm text-gray-700 border-b">${this.escapeHtml(cell)}</td>`;
            });

            tableHTML += '</tr>';
        });

        tableHTML += `
                    </tbody>
                </table>
            </div>
        `;

        return tableHTML;
    }

    renderStructuredTable(formattedData) {
        const { headers, rows } = formattedData;

        let tableHTML = `
            <div class="overflow-x-auto">
                <table class="min-w-full bg-white border border-gray-300 rounded-lg">
                    <thead class="bg-gray-50">
                        <tr>
        `;

        headers.forEach(header => {
            tableHTML += `<th class="px-4 py-2 text-left text-sm font-medium text-gray-700 border-b">${this.escapeHtml(header)}</th>`;
        });

        tableHTML += `
                        </tr>
                    </thead>
                    <tbody>
        `;

        rows.forEach((row, index) => {
            const rowClass = index % 2 === 0 ? 'bg-white' : 'bg-gray-50';
            tableHTML += `<tr class="${rowClass} hover:bg-blue-50">`;

            row.forEach(cell => {
                tableHTML += `<td class="px-4 py-2 text-sm text-gray-700 border-b">${this.escapeHtml(cell)}</td>`;
            });

            tableHTML += '</tr>';
        });

        tableHTML += `
                    </tbody>
                </table>
            </div>
        `;

        return tableHTML;
    }

    showError(message) {
        document.getElementById('welcome-message').classList.add('hidden');
        document.getElementById('loading-message').classList.add('hidden');
        document.getElementById('results-content').classList.add('hidden');

        const errorElement = document.getElementById('error-message');
        document.getElementById('error-text').textContent = message;
        errorElement.classList.remove('hidden');
        errorElement.classList.add('fade-in');
    }

    setSubmitButtonLoading(isLoading) {
        const submitButton = document.getElementById('submit-query');
        const submitText = document.getElementById('submit-text');
        const submitSpinner = document.getElementById('submit-spinner');

        if (isLoading) {
            submitButton.disabled = true;
            submitText.textContent = 'Processing...';
            submitSpinner.classList.remove('hidden');
        } else {
            submitButton.disabled = false;
            submitText.textContent = 'Execute Query';
            submitSpinner.classList.add('hidden');
        }
    }

    updateSQL(sqlQuery, executionTime) {
        // Clean up the SQL query for display
        let cleanedSQL = sqlQuery;
        if (sqlQuery.includes('query') && sqlQuery.includes(':')) {
            // Extract SQL from tool input format like "{'query': 'SELECT ...'}"
            const match = sqlQuery.match(/['"]query['"]:\s*['"]([^'"]+)['"]/);
            if (match) {
                cleanedSQL = match[1];
            }
        }

        // Further clean up common patterns
        cleanedSQL = cleanedSQL
            .replace(/\\n/g, '\n')
            .replace(/\\t/g, '\t')
            .replace(/\\\\/g, '\\');

        document.getElementById('sql-content').innerHTML = `
            <pre class="text-sm text-gray-300">${this.escapeHtml(cleanedSQL)}</pre>
        `;
        document.getElementById('execution-time').textContent = `${executionTime}ms`;
    }

    async loadDatabaseStatus() {
        try {
            const response = await fetch('/api/database/status');
            const data = await response.json();

            document.getElementById('db-status').textContent = data.status;
            document.getElementById('db-records').textContent = data.record_count?.toLocaleString() || '-';

            if (data.last_updated) {
                const date = new Date(data.last_updated);
                document.getElementById('db-updated').textContent = date.toLocaleDateString();
            }

            // Update connection status indicator
            const statusElement = document.getElementById('db-status');
            if (data.status === 'Connected') {
                statusElement.className = 'text-sm font-medium text-green-600';
            } else {
                statusElement.className = 'text-sm font-medium text-red-600';
            }

        } catch (error) {
            document.getElementById('db-status').textContent = 'Error';
            document.getElementById('db-status').className = 'text-sm font-medium text-red-600';
        }
    }

    async loadDatabaseSchema() {
        try {
            const response = await fetch('/api/database/schema');
            const data = await response.json();

            const schemaContainer = document.getElementById('schema-content');

            if (data.schema && data.schema.length > 0) {
                let schemaHTML = '';

                data.schema.forEach(table => {
                    schemaHTML += `
                        <div class="border border-gray-200 rounded-lg p-3 bg-white">
                            <h4 class="font-medium text-gray-800 mb-2">${table.table_name}</h4>
                            <div class="space-y-1">
                    `;

                    table.columns.forEach(column => {
                        schemaHTML += `
                            <div class="flex justify-between text-xs">
                                <span class="text-gray-700">${column.name}</span>
                                <span class="text-gray-500">${column.type}</span>
                            </div>
                        `;
                    });

                    schemaHTML += `
                            </div>
                        </div>
                    `;
                });

                schemaContainer.innerHTML = schemaHTML;
            } else {
                schemaContainer.innerHTML = '<p class="text-gray-500 text-sm">No schema information available</p>';
            }

        } catch (error) {
            document.getElementById('schema-content').innerHTML = '<p class="text-red-500 text-sm">Error loading schema</p>';
        }
    }

    addToHistory(query, result) {
        const historyItem = {
            query: query,
            result: result.substring(0, 100) + (result.length > 100 ? '...' : ''),
            timestamp: new Date().toISOString()
        };

        this.queryHistory.unshift(historyItem);
        this.queryHistory = this.queryHistory.slice(0, 10); // Keep only last 10
        localStorage.setItem('queryHistory', JSON.stringify(this.queryHistory));
        this.renderQueryHistory();
    }

    renderQueryHistory() {
        const historyContainer = document.getElementById('query-history');

        if (this.queryHistory.length === 0) {
            historyContainer.innerHTML = '<p class="text-gray-500 text-sm">No recent queries</p>';
            return;
        }

        let historyHTML = '';
        this.queryHistory.forEach(item => {
            const date = new Date(item.timestamp).toLocaleDateString();
            historyHTML += `
                <button class="w-full text-left p-2 bg-gray-50 hover:bg-gray-100 rounded text-xs border" onclick="app.loadHistoryQuery('${this.escapeHtml(item.query)}')">
                    <div class="font-medium text-gray-700 mb-1">${this.escapeHtml(item.query.substring(0, 40))}${item.query.length > 40 ? '...' : ''}</div>
                    <div class="text-gray-500">${date}</div>
                </button>
            `;
        });

        historyContainer.innerHTML = historyHTML;
    }

    loadHistoryQuery(query) {
        document.getElementById('query-input').value = query;
    }

    copySQLToClipboard() {
        const sqlContent = document.getElementById('sql-content').textContent;
        navigator.clipboard.writeText(sqlContent).then(() => {
            // Show temporary feedback
            const button = document.getElementById('copy-sql');
            const originalText = button.textContent;
            button.textContent = 'Copied!';
            setTimeout(() => {
                button.textContent = originalText;
            }, 2000);
        });
    }

    exportResults(format) {
        // Check if we have structured data
        if (this.currentResultData && this.currentResultData.type === 'table') {
            if (format === 'csv') {
                this.exportStructuredAsCSV(this.currentResultData);
            } else if (format === 'json') {
                this.exportStructuredAsJSON(this.currentResultData);
            }
            return;
        }

        // Fallback to DOM table extraction
        const resultsContent = document.getElementById('results-content');
        const table = resultsContent.querySelector('table');

        if (!table) {
            alert('No tabular data available to export');
            return;
        }

        if (format === 'csv') {
            this.exportAsCSV(table);
        } else if (format === 'json') {
            this.exportAsJSON(table);
        }
    }

    exportAsCSV(table) {
        const rows = Array.from(table.querySelectorAll('tr'));
        const csv = rows.map(row => {
            const cells = Array.from(row.querySelectorAll('th, td'));
            return cells.map(cell => `"${cell.textContent.replace(/"/g, '""')}"`).join(',');
        }).join('\n');

        this.downloadFile(csv, 'query_results.csv', 'text/csv');
    }

    exportAsJSON(table) {
        const headers = Array.from(table.querySelectorAll('thead th')).map(th => th.textContent);
        const rows = Array.from(table.querySelectorAll('tbody tr'));

        const data = rows.map(row => {
            const cells = Array.from(row.querySelectorAll('td'));
            const rowData = {};
            headers.forEach((header, index) => {
                rowData[header] = cells[index]?.textContent || '';
            });
            return rowData;
        });

        this.downloadFile(JSON.stringify(data, null, 2), 'query_results.json', 'application/json');
    }

    exportStructuredAsCSV(structuredData) {
        const { headers, rows } = structuredData;

        // Create CSV content
        const csvHeaders = headers.map(h => `"${h.replace(/"/g, '""')}"`).join(',');
        const csvRows = rows.map(row =>
            row.map(cell => `"${String(cell).replace(/"/g, '""')}"`).join(',')
        );

        const csvContent = [csvHeaders, ...csvRows].join('\n');
        this.downloadFile(csvContent, 'query_results.csv', 'text/csv');
    }

    exportStructuredAsJSON(structuredData) {
        const { headers, rows } = structuredData;

        // Convert to array of objects
        const data = rows.map(row => {
            const rowData = {};
            headers.forEach((header, index) => {
                rowData[header] = row[index] || '';
            });
            return rowData;
        });

        this.downloadFile(JSON.stringify(data, null, 2), 'query_results.json', 'application/json');
    }

    downloadFile(content, filename, mimeType) {
        const blob = new Blob([content], { type: mimeType });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    }

    escapeHtml(unsafe) {
        if (typeof unsafe !== 'string') return '';
        return unsafe
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }
}

// Initialize the application
const app = new ChainLyticsApp(); 