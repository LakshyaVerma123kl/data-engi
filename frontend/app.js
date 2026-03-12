const API_BASE = 'http://localhost:8000/api';

const state = {
    revenue: [],
    customers: [],
    categories: [],
    regions: [],
    charts: {}
};

async function fetchData(endpoint) {
    const res = await fetch(`${API_BASE}/${endpoint}`);
    if (!res.ok) throw new Error(`Failed to fetch ${endpoint} (Status: ${res.status})`);
    return await res.json();
}

async function initDashboard() {
    const loading = document.getElementById('global-loading');
    const errorEl = document.getElementById('global-error');
    const content = document.getElementById('dashboard-content');
    
    loading.style.display = 'block';
    errorEl.style.display = 'none';
    content.classList.add('hidden');

    try {
        const [revenue, customers, categories, regions] = await Promise.all([
            fetchData('revenue'),
            fetchData('top-customers'),
            fetchData('categories'),
            fetchData('regions')
        ]);

        state.revenue = revenue;
        state.customers = customers;
        state.categories = categories;
        state.regions = regions;

        renderRevenueChart(revenue);
        renderRegionCards(regions);
        renderCategoryChart(categories);
        renderCustomersTable(customers);

        setupFilters();

        loading.style.display = 'none';
        content.classList.remove('hidden');

    } catch (err) {
        console.error(err);
        loading.style.display = 'none';
        errorEl.textContent = `Error loading dashboard data: ${err.message}. Make sure the backend server and API are running.`;
        errorEl.style.display = 'block';
    }
}

function renderRevenueChart(data) {
    const ctx = document.getElementById('revenueChart').getContext('2d');
    
    // sorting just in case
    data.sort((a,b) => a.order_year_month.localeCompare(b.order_year_month));
    
    const labels = data.map(d => d.order_year_month);
    const amounts = data.map(d => parseFloat(d.total_revenue).toFixed(2));

    if (state.charts.revenue) state.charts.revenue.destroy();

    state.charts.revenue = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Monthly Revenue ($)',
                data: amounts,
                borderColor: '#2563eb',
                backgroundColor: 'rgba(37, 99, 235, 0.1)',
                fill: true,
                tension: 0.3
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                y: { beginAtZero: true }
            }
        }
    });
}

function renderRegionCards(data) {
    const container = document.getElementById('region-container');
    container.innerHTML = '';
    
    data.forEach(reg => {
        const rev = parseFloat(reg.total_revenue).toLocaleString('en-US', {style:'currency', currency:'USD'});
        const avg = parseFloat(reg.average_revenue_per_customer).toLocaleString('en-US', {style:'currency', currency:'USD'});
        
        const card = document.createElement('div');
        card.className = 'border rounded p-3 bg-gray-50 flex flex-col items-center text-center';
        card.innerHTML = `
            <div class="text-sm text-gray-500 font-semibold uppercase mb-1">${reg.region}</div>
            <div class="text-xl font-bold text-gray-900">${rev}</div>
            <div class="text-xs text-gray-600 mt-2">${reg.number_of_customers} Customers | ${reg.number_of_orders} Orders</div>
            <div class="text-xs text-blue-600 mt-1">Avg/Cust: ${avg}</div>
        `;
        container.appendChild(card);
    });
}

function renderCategoryChart(data) {
    const ctx = document.getElementById('categoryChart').getContext('2d');
    
    const labels = data.map(d => d.category);
    const revenues = data.map(d => parseFloat(d.total_revenue));
    
    const bgColors = ['#f87171', '#fbbf24', '#34d399', '#60a5fa', '#a78bfa', '#fbcfe8'];

    if (state.charts.category) state.charts.category.destroy();

    state.charts.category = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: revenues,
                backgroundColor: bgColors,
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'bottom', labels: { boxWidth: 12 } }
            }
        }
    });
}

function renderCustomersTable(data) {
    const tbody = document.getElementById('customers-table-body');
    tbody.innerHTML = '';

    if (data.length === 0) {
        tbody.innerHTML = `<tr><td colspan="4" class="text-center py-4 text-gray-500">No customers found.</td></tr>`;
        return;
    }

    data.forEach(c => {
        const churnBadge = c.churned == true || c.churned === 'True' 
            ? '<span class="bg-red-100 text-red-800 text-xs px-2 py-1 rounded-full border border-red-200">Churned</span>' 
            : '<span class="bg-green-100 text-green-800 text-xs px-2 py-1 rounded-full border border-green-200">Active</span>';
        
        const tr = document.createElement('tr');
        tr.className = "hover:bg-gray-50";
        tr.innerHTML = `
            <td class="px-3 py-3 font-medium text-gray-900">${c.name}</td>
            <td class="px-3 py-3 text-gray-600">${c.region}</td>
            <td class="px-3 py-3 text-gray-900 font-semibold">$${parseFloat(c.total_spend).toFixed(2)}</td>
            <td class="px-3 py-3 text-center">${churnBadge}</td>
        `;
        tbody.appendChild(tr);
    });
}

function setupFilters() {
    // 1. Chart Date Filter
    document.getElementById('apply-date-filter').addEventListener('click', () => {
        const start = document.getElementById('date-start').value;
        const end = document.getElementById('date-end').value;
        
        let filtered = state.revenue;
        if (start) Object.assign(filtered, filtered.filter(d => d.order_year_month >= start));
        if (end) Object.assign(filtered, filtered.filter(d => d.order_year_month <= end));
        
        // Proper array filter implementation
        filtered = state.revenue.filter(d => {
            let pass = true;
            if (start && d.order_year_month < start) pass = false;
            if (end && d.order_year_month > end) pass = false;
            return pass;
        });

        renderRevenueChart(filtered);
    });

    // 2. Customer Search
    document.getElementById('customer-search').addEventListener('input', (e) => {
        const query = e.target.value.toLowerCase();
        const filtered = state.customers.filter(c => 
            c.name.toLowerCase().includes(query) || c.region.toLowerCase().includes(query)
        );
        renderCustomersTable(filtered);
    });

    // 3. Customer Sorting
    let isAsc = true;
    document.getElementById('sort-spend').addEventListener('click', () => {
        isAsc = !isAsc;
        const sorted = [...state.customers].sort((a,b) => isAsc ? a.total_spend - b.total_spend : b.total_spend - a.total_spend);
        renderCustomersTable(sorted);
    });

    document.getElementById('sort-region').addEventListener('click', () => {
        isAsc = !isAsc;
        const sorted = [...state.customers].sort((a,b) => isAsc ? a.region.localeCompare(b.region) : b.region.localeCompare(a.region));
        renderCustomersTable(sorted);
    });
}

window.addEventListener('DOMContentLoaded', initDashboard);
