document.addEventListener('DOMContentLoaded', () => {

    const userId = localStorage.getItem('user_id');
    const userName = localStorage.getItem('user_name');

    const authButtons = document.getElementById('auth-buttons');
    const userInfo = document.getElementById('user-info');
    const welcomeText = document.getElementById('welcome-text');
    const btnLogout = document.getElementById('btn-logout');

    if (userId) {
        if (authButtons) authButtons.style.display = 'none';
        if (userInfo) userInfo.style.display = 'flex';
        if (welcomeText) welcomeText.textContent = 'Привет, ' + userName + '!';
        if (btnLogout) btnLogout.addEventListener('click', () => {
            localStorage.clear();
            window.location.href = '/';
        });
    } else {
        if (authButtons) authButtons.style.display = 'flex';
        if (userInfo) userInfo.style.display = 'none';
    }

    function requireAuth() {
        if (!userId) {
            showAlert('Требуется авторизация', 'Войдите или зарегистрируйтесь', '/login');
            return false;
        }
        return true;
    }

    const h2 = document.getElementById('h2-main');
    const btnResume = document.getElementById('btn-left');
    const btnEmployer = document.getElementById('btn-right');
    const resumeSection = document.getElementById('resume-section');
    const employerSection = document.getElementById('employer-section');
    let typingTimer = null;

    function typeText(element, text, speed = 60) {
        if (!element) return;
        if (typingTimer) clearInterval(typingTimer);
        element.textContent = '';
        let i = 0;
        typingTimer = setInterval(() => {
            element.textContent += text[i];
            i++;
            if (i >= text.length) { clearInterval(typingTimer); typingTimer = null; }
        }, speed);
    }

    if (btnResume) {
        btnResume.addEventListener('click', () => {
            if (!requireAuth()) return;
            typeText(h2, 'Я хочу создать резюме...');
            btnResume.classList.add('active');
            if (btnEmployer) btnEmployer.classList.remove('active');
            if (employerSection) employerSection.classList.remove('open');
            setTimeout(() => { if (resumeSection) resumeSection.classList.add('open'); }, 200);
        });
    }

    if (btnEmployer) {
        btnEmployer.addEventListener('click', () => {
            if (!requireAuth()) return;
            typeText(h2, 'Я работодатель...');
            btnEmployer.classList.add('active');
            if (btnResume) btnResume.classList.remove('active');
            if (resumeSection) resumeSection.classList.remove('open');
            setTimeout(() => { if (employerSection) employerSection.classList.add('open'); }, 200);
        });
    }

    const loadingMessages = [
        "Инициализация...",
        "Начинаем составлять ваше резюме...",
        "Изучаем ваш опыт...",
        "Анализируем навыки...",
        "Формируем структуру...",
        "Подбираем формулировки...",
        "Почти готово...",
        "Финальные штрихи..."
    ];

    let loadingMsgIndex = 0;
    let loadingInterval;

    function showLoading() {
        const overlay = document.getElementById('loading-overlay');
        const textEl = document.getElementById('loading-text');
        if (!overlay || !textEl) return;
        overlay.style.display = 'flex';
        loadingMsgIndex = 0;
        textEl.textContent = loadingMessages[0];
        loadingInterval = setInterval(() => {
            loadingMsgIndex = (loadingMsgIndex + 1) % loadingMessages.length;
            textEl.style.opacity = 0;
            setTimeout(() => {
                textEl.textContent = loadingMessages[loadingMsgIndex];
                textEl.style.opacity = 1;
            }, 300);
        }, 1500);
    }

    function hideLoading() {
        const overlay = document.getElementById('loading-overlay');
        if (!overlay) return;
        overlay.style.display = 'none';
        clearInterval(loadingInterval);
    }

    const loadingTextEl = document.getElementById('loading-text');
    if (loadingTextEl) loadingTextEl.style.transition = 'opacity 0.3s ease';

    let lastGeneratedResume = '';
    let lastResumeId = null;

    const btnSendResume = document.getElementById('btn-send-resume');
    if (btnSendResume) {
        btnSendResume.addEventListener('click', async () => {
            const input = document.getElementById('resume-input');
            const text = input ? input.value.trim() : '';
            if (!text) {
                showAlert('Ошибка', 'Введите описание');
                return;
            }

            showLoading();

            try {
                const response = await fetch('/api/generate_resume', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ description: text })
                });

                const data = await response.json();
                if (response.ok) {
                    lastGeneratedResume = data.resume_text;
                    const preview = document.getElementById('resume-preview');
                    const textEl = document.getElementById('resume-text');
                    if (textEl) textEl.textContent = data.resume_text;
                    if (preview) preview.style.display = 'block';
                } else {
                    showAlert('Ошибка', data.detail || 'Ошибка генерации');
                }
            } catch (error) {
                showAlert('Ошибка', 'Ошибка соединения с сервером');
            } finally {
                hideLoading();
            }
        });
    }

    const btnSaveResume = document.getElementById('btn-save-resume');
    if (btnSaveResume) {
        btnSaveResume.addEventListener('click', async () => {
            if (!lastGeneratedResume) {
                showAlert('Ошибка', 'Сначала сгенерируйте резюме');
                return;
            }

            showLoading();

            try {
                const response = await fetch('/api/resumes', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        user_id: parseInt(userId),
                        title: lastGeneratedResume.split('\n')[0].slice(0, 50),
                        raw_text: lastGeneratedResume
                    })
                });

                const data = await response.json();
                if (response.ok) {
                    lastResumeId = data.resume_id;
                    showAlert('Успех', 'Резюме сохранено! ID: ' + data.resume_id);
                } else {
                    showAlert('Ошибка', data.detail || 'Ошибка сохранения');
                }
            } catch (error) {
                showAlert('Ошибка', 'Ошибка соединения с сервером');
            } finally {
                hideLoading();
            }
        });
    }

    function downloadResume(format) {
        if (!lastResumeId) {
            showAlert('Ошибка', 'Сначала сохраните резюме');
            return;
        }
        window.location.href = '/api/resumes/' + lastResumeId + '/export/' + format;
    }

    const btnDownloadDocx = document.getElementById('btn-download-docx');
    if (btnDownloadDocx) btnDownloadDocx.addEventListener('click', () => downloadResume('docx'));

    const btnDownloadPdf = document.getElementById('btn-download-pdf');
    if (btnDownloadPdf) btnDownloadPdf.addEventListener('click', () => downloadResume('pdf'));

    const btnDownloadXlsx = document.getElementById('btn-download-xlsx');
    if (btnDownloadXlsx) btnDownloadXlsx.addEventListener('click', () => downloadResume('xlsx'));

    const dropzone = document.getElementById('dropzone');
    const fileInput = document.getElementById('file-input');
    const uploadedFilesDiv = document.getElementById('uploaded-files');
    let uploadedFileList = [];

    if (dropzone && fileInput) {
        dropzone.addEventListener('click', () => fileInput.click());

        fileInput.addEventListener('change', (e) => {
            handleFiles(e.target.files);
        });

        dropzone.addEventListener('dragover', (e) => {
            e.preventDefault();
            dropzone.classList.add('dragover');
        });

        dropzone.addEventListener('dragleave', () => {
            dropzone.classList.remove('dragover');
        });

        dropzone.addEventListener('drop', (e) => {
            e.preventDefault();
            dropzone.classList.remove('dragover');
            handleFiles(e.dataTransfer.files);
        });
    }

    function handleFiles(files) {
        for (let file of files) {
            uploadedFileList.push(file);
        }
        updateUploadedFilesDisplay();
    }

    function updateUploadedFilesDisplay() {
        if (uploadedFilesDiv) {
            uploadedFilesDiv.innerHTML = uploadedFileList.map((f, i) =>
                '<div style="padding:5px; background:#f8f3e6; border-radius:5px; margin:5px 0;">' +
                f.name +
                ' <button onclick="removeFile(' + i + ')" style="float:right; border:none; background:none; cursor:pointer; color:#A63D55;">✕</button>' +
                '</div>'
            ).join('');
        }
    }

    window.removeFile = function(index) {
        uploadedFileList.splice(index, 1);
        updateUploadedFilesDisplay();
    };

    const btnAnalyze = document.getElementById('btn-analyze-files');
    if (btnAnalyze) {
        btnAnalyze.addEventListener('click', async () => {
            const requirementsEl = document.getElementById('employer-requirements');
            const requirements = requirementsEl ? requirementsEl.value.trim() : '';

            if (uploadedFileList.length === 0) {
                showAlert('Ошибка', 'Сначала загрузите файлы');
                return;
            }
            if (!requirements) {
                showAlert('Ошибка', 'Опишите требования к кандидату');
                return;
            }

            showLoading();

            try {
                const formData = new FormData();
                uploadedFileList.forEach(f => formData.append('files', f));
                formData.append('requirements', requirements);

                const resp = await fetch('/api/employer/analyze', {
                    method: 'POST',
                    body: formData
                });

                const data = await resp.json();
                const resultDiv = document.getElementById('employer-analysis-result');
                if (resultDiv) {
                    resultDiv.style.display = 'block';
                    if (resp.ok) {
                        resultDiv.innerHTML = '<div style="color:#596447; white-space:pre-wrap;">' + data.analysis + '</div>';
                    } else {
                        resultDiv.innerHTML = '<div style="color:#A63D55;">Ошибка: ' + (data.detail || 'неизвестная ошибка') + '</div>';
                    }
                }
            } catch (e) {
                showAlert('Ошибка', 'Ошибка соединения');
            } finally {
                hideLoading();
            }
        });
    }

    const btnSendEmployer = document.getElementById('btn-send-employer');
    if (btnSendEmployer) {
        btnSendEmployer.addEventListener('click', async () => {
            const textarea = document.getElementById('employer-textarea');
            const text = textarea ? textarea.value.trim() : '';
            if (!text) {
                showAlert('Ошибка', 'Введите описание вакансии');
                return;
            }

            showLoading();

            try {
                const resp = await fetch('/api/vacancies', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        user_id: parseInt(userId),
                        title: text.slice(0, 50),
                        description: text
                    })
                });

                const data = await resp.json();
                if (resp.ok) {
                    showAlert('Успех', 'Вакансия создана! ID: ' + data.vacancy_id);
                    window.currentVacancyId = data.vacancy_id;
                } else {
                    showAlert('Ошибка', data.detail || 'Ошибка создания вакансии');
                }
            } catch (e) {
                showAlert('Ошибка', 'Ошибка соединения');
            } finally {
                hideLoading();
            }
        });
    }

    const btnMatch = document.getElementById('btn-match-candidates');
    if (btnMatch) {
        btnMatch.addEventListener('click', async () => {
            const textarea = document.getElementById('employer-textarea');
            const text = textarea ? textarea.value.trim() : '';

            let vacancyId = window.currentVacancyId;

            if (!vacancyId && text) {
                try {
                    const vacResp = await fetch('/api/vacancies', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            user_id: parseInt(userId),
                            title: text.slice(0, 50),
                            description: text
                        })
                    });
                    const vacData = await vacResp.json();
                    if (vacResp.ok) {
                        vacancyId = vacData.vacancy_id;
                        window.currentVacancyId = vacancyId;
                    } else {
                        showAlert('Ошибка', vacData.detail || 'Ошибка создания вакансии');
                        return;
                    }
                } catch (e) {
                    showAlert('Ошибка', 'Ошибка соединения');
                    return;
                }
            }

            if (!vacancyId) {
                showAlert('Ошибка', 'Сначала создайте вакансию');
                return;
            }

            showLoading();

            try {
                const matchResp = await fetch('/api/bulk_match', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ vacancy_id: vacancyId })
                });

                const matchData = await matchResp.json();
                const resultsDiv = document.getElementById('match-results');

                if (resultsDiv) {
                    resultsDiv.style.display = 'block';
                    if (matchResp.ok && matchData.results) {
                        let html = '<h3 style="color:#596447;">Топ кандидатов:</h3>';
                        matchData.results.slice(0, 10).forEach((r, i) => {
                            const percent = Math.round(r.score * 100);
                            html += '<div style="padding:10px; background:#f8f3e6; border-radius:8px; margin:8px 0; display:flex; justify-content:space-between;">' +
                                '<span><b>' + (i + 1) + '.</b> ' + (r.title || 'Резюме #' + r.resume_id) + '</span>' +
                                '<span style="color:#A63D55; font-weight:bold;">' + percent + '%</span>' +
                                '</div>';
                        });
                        resultsDiv.innerHTML = html;
                    } else {
                        resultsDiv.innerHTML = '<div style="color:#A63D55;">' + (matchData.detail || 'Ошибка подбора') + '</div>';
                    }
                }
            } catch (e) {
                showAlert('Ошибка', 'Ошибка соединения');
            } finally {
                hideLoading();
            }
        });
    }

    function autoResize(textarea) {
        textarea.style.height = 'auto';
        const newHeight = Math.min(textarea.scrollHeight, 220);
        textarea.style.height = newHeight + 'px';
    }

    const resumeInput = document.getElementById('resume-input');
    if (resumeInput) {
        resumeInput.addEventListener('input', () => autoResize(resumeInput));
    }

    const employerReqs = document.getElementById('employer-requirements');
    if (employerReqs) {
        employerReqs.addEventListener('input', () => autoResize(employerReqs));
    }

    const employerVacancy = document.getElementById('employer-textarea');
    if (employerVacancy) {
        employerVacancy.addEventListener('input', () => autoResize(employerVacancy));
    }

    const btnSaveReport = document.getElementById('btn-save-report');
    if (btnSaveReport) {
        btnSaveReport.addEventListener('click', async () => {
            const resultDiv = document.getElementById('employer-analysis-result');
            const analysisText = resultDiv ? resultDiv.textContent : '';
            const requirementsEl = document.getElementById('employer-requirements');
            const requirements = requirementsEl ? requirementsEl.value : '';

            if (!analysisText) {
                showAlert('Ошибка', 'Сначала проанализируйте файлы');
                return;
            }

            showLoading();

            try {
                const resp = await fetch('/api/employer/save_report', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        user_id: parseInt(userId),
                        requirements: requirements,
                        analysis: analysisText,
                        files: uploadedFileList.map(f => f.name)
                    })
                });

                const data = await resp.json();
                if (resp.ok) {
                    showAlert('Успех', 'Отчёт сохранён! ID: ' + data.report_id);
                } else {
                    showAlert('Ошибка', data.detail || 'Ошибка сохранения');
                }
            } catch (e) {
                showAlert('Ошибка', 'Ошибка соединения');
            } finally {
                hideLoading();
            }
        });
    }

    if (btnAnalyze) {
        btnAnalyze.addEventListener('click', () => {
            setTimeout(() => {
                const resultDiv = document.getElementById('employer-analysis-result');
                const btnSave = document.getElementById('btn-save-report');
                if (resultDiv && resultDiv.textContent.trim() && btnSave) {
                    btnSave.style.display = 'block';
                }
            }, 1000);
        });
    }

}); 