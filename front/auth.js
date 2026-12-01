function showAlert(title, message, redirectTo = null) {
    const overlay = document.createElement('div');
    overlay.className = 'custom-alert-overlay';
    
    overlay.innerHTML = `
        <div class="custom-alert-box">
            <h2 class="custom-alert-title">${title}</h2>
            <div class="custom-alert-message">${message}</div>
            <button class="custom-alert-btn" id="alert-ok-btn">ОК</button>
        </div>
    `;
    
    document.body.appendChild(overlay);
    setTimeout(() => overlay.classList.add('show'), 10);
    
    document.getElementById('alert-ok-btn').addEventListener('click', () => {
        overlay.classList.remove('show');
        setTimeout(() => {
            overlay.remove();
            if (redirectTo) window.location.href = redirectTo;
        }, 300);
    });
}

const registerForm = document.getElementById('registerForm');
const roleSelect = document.getElementById('role');

if (roleSelect && localStorage.getItem('preferred_role')) {
    roleSelect.value = localStorage.getItem('preferred_role');
}

if (registerForm) {
    registerForm.addEventListener('submit', async (e) => {
        e.preventDefault(); 

        const name = document.getElementById('username').value;
        const email = document.getElementById('email').value;
        const role = document.getElementById('role').value;
        const password = document.getElementById('password').value;
        const passwordConfirm = document.getElementById('password_confirm').value;

        if (password !== passwordConfirm) {
            showAlert('Ошибка', 'Пароли не совпадают!');
            return;
        }

        try {
            const response = await fetch('/api/register', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name, email, password, role })
            });

            const data = await response.json();

            if (response.ok) {
                showAlert('Успех! 🎉', 'Регистрация проведена! Перенаправление на страницу входа...', '/login');
            } else {
                showAlert('Ошибка', data.detail || 'Ошибка регистрации');
            }
        } catch (error) {
            showAlert('Ошибка', 'Ошибка соединения с сервером');
        }
    });
}

const loginForm = document.getElementById('loginForm');

if (loginForm) {
    loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();

        const email = document.getElementById('email').value;
        const password = document.getElementById('password').value;

        try {
            const response = await fetch('/api/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email, password })
            });

            const data = await response.json();

            if (response.ok) {
                localStorage.setItem('user_id', data.user_id);
                localStorage.setItem('user_name', data.name);
                localStorage.setItem('user_role', data.role);
                window.location.href = '/'; 
            } else {
                showAlert('Ошибка', data.detail || 'Неверный email или пароль');
            }
        } catch (error) {
            showAlert('Ошибка', 'Ошибка соединения с сервером');
        }
    });
}