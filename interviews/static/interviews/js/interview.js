// Global state
let sessionId = null;
let latestSessionId = null;
let questions = [];
let timers = {};
let chartInstance = null;
let chartType = 'bar';
const videoState = {}; // per-question video state
const live = {
    currentQuestion: null,
    mediaStream: null,
    mediaRecorder: null,
    chunks: [],
    lastResponseId: null,
};

// HTML escape helper to prevent XSS
function escapeHTML(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

// CSRF helper
function getCSRFToken() {
    const cookieValue = document.cookie.match('(^|;)\\s*csrftoken\\s*=\\s*([^;]+)');
    return cookieValue ? cookieValue.pop() : "";
}

// Clamp helper for chart values function
function clamp(val) {
    if (val == null) return 0;
    return Math.max(0, Math.min(1, val));
}

// Download transcript helper function
function downloadTranscript(idx, transcript) {
    if (!transcript) {
        alert("No transcript available.");
        return;
    }
    const blob = new Blob([transcript], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `transcript_Q${idx+1}.txt`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

// Modern popup helper function
function showNoSessionModal() {
    const modal = new bootstrap.Modal(document.getElementById('noSessionModal'));
    modal.show();
}

// Resume upload handler
document.getElementById('resumeFile').addEventListener('change', async (e) => {
    // Only allow upload if a session is active
    if (!sessionId) {
        showNoSessionModal(); // modern modal warning
        e.target.value = ""; // reset file input
        return;
    }

    const file = e.target.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("resume", file);
    formData.append("session_id", sessionId);

    try {
        const res = await fetch("/api/upload_resume/", {
            method: "POST",
            headers: { "X-CSRFToken": getCSRFToken() },
                                body: formData
        });

        if (res.ok) {
            const result = await res.json();
            console.log("Resume uploaded:", result);

            // ✅ Success toast
            new bootstrap.Toast(document.getElementById('resumeToastSuccess')).show();

            // Update Report tab download button
            const resumeBtn = document.getElementById("resumeDownloadBtn");
            if (resumeBtn) {
                resumeBtn.href = result.file;
                resumeBtn.classList.remove("d-none");
            }
        } else {
            console.error(await res.text());

            // ❌ Failure toast
            new bootstrap.Toast(document.getElementById('resumeToastFail')).show();
        }
    } catch (err) {
        console.error("Resume upload error:", err);

        // ❌ Failure toast
        new bootstrap.Toast(document.getElementById('resumeToastFail')).show();
    }
});

// History rendering handler
function renderSessions(sessions) {
    const list = document.getElementById("sessionsList");
    list.innerHTML = "";

    sessions.forEach(s => {
        const card = document.createElement("div");
        card.className = "col-md-6"; // grid layout
        const dateStr = new Date(s.created_at).toLocaleString("en-IN", {
            day: "2-digit", month: "short", year: "numeric",
            hour: "2-digit", minute: "2-digit"
        });

        card.innerHTML = `
        <div class="card p-3 shadow-sm h-100">
        <h6>Session #${s.id} — ${s.role} (${s.seniority})</h6>
        <small class="text-muted">${dateStr}</small>
        <div class="mt-2">
        ${s.resume_file ? `
            <span class="badge bg-success me-2" title="Resume available for this session">
            📄 Resume Uploaded
            </span>
            <a href="${s.resume_file}" class="btn btn-sm btn-outline-secondary" download>
            ⬇️ Download Resume
            </a>
            ` : `
            <span class="badge bg-secondary">No Resume</span>
            `}
            </div>
            <button class="btn btn-primary btn-sm mt-3" onclick="viewReport(${s.id})">
            View Report
            </button>
            </div>
            `;

            list.appendChild(card);
    });
}

// -------------------- Tabs --------------------

function switchTab(tab) {
    // deactivate all tab buttons
    document.querySelectorAll('.btn-outline-primary').forEach(b => b.classList.remove('active'));
    // hide all tab contents
    document.querySelectorAll('.tab-content').forEach(c => c.classList.add('d-none'));
    // activate clicked tab
    document.getElementById(`tab-${tab}`).classList.add('active');
    // show corresponding content
    document.getElementById(`content-${tab}`).classList.remove('d-none');
}

document.getElementById('tab-questions').addEventListener('click', () => switchTab('questions'));
document.getElementById('tab-chat').addEventListener('click', () => switchTab('chat'));
document.getElementById('tab-report').addEventListener('click', () => switchTab('report'));
document.getElementById('tab-history').addEventListener('click', () => switchTab('history'));
document.getElementById('indiabixBtn').addEventListener('click', () => {
    window.open('https://www.indiabix.com', '_blank');
});

// -------------------- Session --------------------

document.getElementById('start').addEventListener('click', startSession);
document.getElementById('viewReport').addEventListener('click', () => {
    if (!latestSessionId) {
        showNoSessionModal(); // modern popup
        return;
    }
    viewReport(latestSessionId); // always show the latest session
});
document.getElementById('toggleChart').addEventListener('click', () => {
    if (document.getElementById('toggleChart').disabled) return; // safeguard

    chartType = chartType === 'bar' ? 'radar' : 'bar';

    const badge = document.getElementById('chartTypeBadge');
    if (chartType === 'bar') {
        badge.textContent = '📊 Bar Chart';
        badge.className = 'badge bg-info active';
    } else {
        badge.textContent = '🕸️ Radar Chart';
        badge.className = 'badge bg-success active';
    }

    if (latestSessionId) {
        viewReport(latestSessionId);
        return;
    }

    if (chartInstance) {
        const ctx = document.getElementById('reportChart').getContext('2d');
        chartInstance.destroy();

        chartInstance = new Chart(ctx, {
            type: chartType,
            data: chartInstance.data,
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: chartType === 'bar'
                ? { y: { beginAtZero: true, max: 1 } }
                : { r: { beginAtZero: true, max: 1 } },
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                let value = context.raw;
                                let percent = Math.round(value * 100);
                                return `${context.label}: ${percent}%`;
                            }
                        }
                    }
                }
            }
        });
    }
});

async function startSession() {
    const role = document.getElementById('role').value;
    const seniority = document.getElementById('seniority').value;
    const questionCount = Math.max(1, Math.min(25, parseInt(document.getElementById('questionCount').value || '10', 10)));

    const res = await fetch('/api/sessions/start/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCSRFToken() },
                            body: JSON.stringify({ role, seniority, question_count: questionCount })
    });

    if (!res.ok) {
        alert("Failed to start session (403). Are you logged in?");
        return;
    }

    const data = await res.json();

    sessionId = data.id;
    latestSessionId = data.id;

    document.getElementById("resumeUploadLabel").classList.remove("disabled");

    resumeTooltip.setContent({ '.tooltip-inner': 'Upload your resume' });

    document.getElementById('sessionInfo').innerText =
    `Session #${sessionId} for ${data.role} (${data.seniority}) • ${data.question_count} questions`;

    const qres = await fetch(`/api/chat/next/${sessionId}/`);
    const qdata = await qres.json();
    if (qres.ok && !qdata.done && qdata.question) {
        live.currentQuestion = qdata.question;
        renderLiveQuestion(qdata.question, qdata.progress);
        updateLiveSessionScore(qdata.session_score ?? 0);
    } else {
        document.getElementById('liveWaiting').innerText = 'No questions available for this role/level.';
    }
    switchTab('questions');
}

function updateLiveSessionScore(score) {
    const safe = Number.isFinite(score) ? Math.max(0, Math.min(100, Math.round(score))) : 0;
    document.getElementById('liveSessionScore').innerText = `Session Score: ${safe}%`;
}

function renderLiveQuestion(question, progress) {
    document.getElementById('liveWaiting').classList.add('d-none');
    document.getElementById('liveQuestionCard').classList.remove('d-none');
    document.getElementById('liveQuestionMeta').innerText = `[${question.category}] Question ${(progress?.answered ?? 0) + 1} of ${progress?.total ?? '?'}`;
    document.getElementById('liveQuestionText').innerText = question.text;
    document.getElementById('liveAnswerInput').value = '';
    document.getElementById('liveFeedbackBox').innerHTML = '';
    document.getElementById('liveVideoStatus').innerText = 'Idle';
    live.lastResponseId = null;
}

async function initLiveCamera() {
    const status = document.getElementById('liveVideoStatus');
    try {
        if (!live.mediaStream) {
            live.mediaStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
        }
        document.getElementById('livePreview').srcObject = live.mediaStream;
        status.innerText = 'Camera ready.';
        document.getElementById('liveRecBtn').disabled = false;
    } catch (err) {
        console.error(err);
        status.innerText = 'Camera/mic access denied.';
    }
}

function startLiveRecording() {
    const status = document.getElementById('liveVideoStatus');
    if (!live.mediaStream) {
        status.innerText = 'Start camera first.';
        return;
    }
    live.chunks = [];
    live.mediaRecorder = new MediaRecorder(live.mediaStream, { mimeType: 'video/webm' });
    live.mediaRecorder.ondataavailable = (e) => { if (e.data.size) live.chunks.push(e.data); };
    live.mediaRecorder.start();
    status.innerText = 'Recording...';
    document.getElementById('liveRecBtn').disabled = true;
    document.getElementById('liveStopBtn').disabled = false;
}

async function stopLiveRecordingAndUpload() {
    const status = document.getElementById('liveVideoStatus');
    if (!live.mediaRecorder) {
        status.innerText = 'No recording in progress.';
        return;
    }
    await new Promise(resolve => {
        live.mediaRecorder.onstop = resolve;
        live.mediaRecorder.stop();
    });
    const blob = new Blob(live.chunks, { type: 'video/webm' });
    status.innerText = 'Uploading video...';
    await uploadLiveVideo(blob);
    document.getElementById('liveRecBtn').disabled = false;
    document.getElementById('liveStopBtn').disabled = true;
}

async function uploadLiveVideo(blob) {
    const status = document.getElementById('liveVideoStatus');
    if (!live.lastResponseId) {
        status.innerText = 'Submit answer first.';
        return;
    }
    const formData = new FormData();
    formData.append("video", blob, `response-${live.lastResponseId}.webm`);
    formData.append("response", live.lastResponseId);
    const res = await fetch('/api/upload_video/', {
        method: 'POST',
        headers: { "X-CSRFToken": getCSRFToken() },
        body: formData,
    });
    if (!res.ok) {
        status.innerText = 'Video upload failed.';
        return;
    }
    const data = await res.json();
    const preview = document.getElementById('livePreview');
    preview.srcObject = null;
    preview.src = data.video_url;
    preview.controls = true;
    preview.play();
    const fbRes = await fetch(`/api/video_feedback/${data.id}/`);
    if (fbRes.ok) {
        const vf = await fbRes.json();
        status.innerHTML = `Duration: ${vf.speech_duration ? vf.speech_duration.toFixed(1) : 'N/A'}s | WPM: ${vf.words_per_minute || 'N/A'} | Pauses: ${vf.pauses || 0}`;
    } else {
        status.innerText = 'Video uploaded.';
    }
}

async function submitLiveAnswer() {
    if (!live.currentQuestion || !sessionId) return;
    const answer = document.getElementById('liveAnswerInput').value.trim();
    if (!answer) {
        document.getElementById('liveFeedbackBox').innerHTML = `<div class="badge bg-warning text-dark">Please type your answer.</div>`;
        return;
    }
    const res = await fetch('/api/chat/submit/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCSRFToken() },
        body: JSON.stringify({
            session_id: sessionId,
            question_id: live.currentQuestion.id,
            answer,
        }),
    });
    if (!res.ok) {
        document.getElementById('liveFeedbackBox').innerHTML = `<div class="badge bg-danger">Failed to submit answer.</div>`;
        return;
    }
    const data = await res.json();
    live.lastResponseId = data.response_id || null;
    updateLiveSessionScore(data.session_score ?? 0);

    const review = data.answer_review || {};
    const feedback = data.feedback || {};
    const isCorrect = /excellent|correct|good/i.test(review.verdict || '');
    const confidence = Math.round((feedback.confidence_score || 0) * 100);
    const overall = Math.round((feedback.overall || 0) * 100);

    document.getElementById('liveFeedbackBox').innerHTML = `
        <div class="card p-3">
            <div class="d-flex gap-2 flex-wrap">
                <span class="badge ${isCorrect ? 'bg-success' : 'bg-danger'}">${isCorrect ? 'Correct' : 'Wrong'}</span>
                <span class="badge bg-info">Confidence: ${confidence}%</span>
                <span class="badge bg-primary">Overall: ${overall}%</span>
            </div>
            <div class="mt-2"><strong>AI Verdict:</strong> ${escapeHTML(review.verdict || 'Partially Correct')}</div>
            <div><strong>Correct Answer:</strong> ${escapeHTML(review.correct_answer || 'No ideal answer provided.')}</div>
            <div><strong>What to Improve:</strong> ${escapeHTML(review.improvement || 'Add more structured and role-specific details.')}</div>
        </div>
    `;

    if (data.done) {
        document.getElementById('liveQuestionMeta').innerText = `Interview Completed`;
        document.getElementById('liveQuestionText').innerText = `Great work. Final session score: ${data.session_score ?? 0}%`;
        live.currentQuestion = null;
        return;
    }

    if (data.next_question) {
        live.currentQuestion = data.next_question;
        renderLiveQuestion(data.next_question, data.progress);
    }
}

// -------------------- Resume Upload Guard --------------------
document.getElementById("resumeUploadLabel").addEventListener("click", (e) => {
    if (!sessionId) {
        e.preventDefault();
        showNoSessionModal(); // your modal popup
    }
});

// -------------------- Tooltip Init --------------------
var resumeTooltip = new bootstrap.Tooltip(document.getElementById('resumeUploadLabel'), {
    trigger: 'hover focus'
});


// -------------------- Questions --------------------

function renderQuestions() {
    const container = document.getElementById('questions');
    container.innerHTML = '';

    questions.forEach(q => {
        const div = document.createElement('div');
        div.className = 'col-md-12';
        div.innerHTML = `
        <div class="card p-4 mb-3 shadow-sm rounded question-section">
        <div class="row g-3 align-items-start">
        <!-- Left side: Question + Answer -->
        <div class="col-md-6">
        <div><strong>[${q.category}]</strong> ${q.text}</div>
        <textarea rows="4" class="form-control mt-2" id="ans-${q.id}" placeholder="Type your answer..."></textarea>
        <div class="d-flex align-items-center mt-2">
        <button data-qid="${q.id}" class="btn btn-sm btn-primary me-2 submit">Submit Answer</button>
        <div id="timer-${q.id}" class="text-muted small"></div>
        </div>
        <div id="fb-${q.id}" class="badge bg-light text-dark mt-2"></div>
        </div>

        <!-- Right side: Video -->
        <div class="col-md-6">
        <video id="preview-${q.id}" class="w-100 rounded border" autoplay playsinline></video>

        <!-- Status + Buttons in one row -->
        <div class="d-flex align-items-center mt-2 gap-2">
        <div id="videoStatus-${q.id}" class="badge bg-secondary flex-shrink-0">Idle</div>
        <div class="btn-group" role="group">
        <button data-qid="${q.id}" class="btn btn-sm btn-outline-success startCam">Start Camera</button>
        <button data-qid="${q.id}" class="btn btn-sm btn-outline-primary startRec" disabled>Start Recording</button>
        <button data-qid="${q.id}" class="btn btn-sm btn-outline-danger stopRec" disabled>Stop & Upload</button>
        </div>
        </div>
        </div>
        `;
        container.appendChild(div);

        if (document.getElementById('enableTimer').checked) startTimer(q.id);

        // Submit
        div.querySelector('.submit').addEventListener('click', async (e) => {
            const qid = e.target.getAttribute('data-qid');
            const ans = document.getElementById(`ans-${qid}`).value;
            await submitAnswer(qid, ans);
        });

        // Camera controls
        div.querySelector('.startCam').addEventListener('click', async (e) => {
            const qid = e.target.getAttribute('data-qid');
            await startCamera(qid);
        });
        div.querySelector('.startRec').addEventListener('click', (e) => {
            const qid = e.target.getAttribute('data-qid');
            startRecording(qid);
        });
        div.querySelector('.stopRec').addEventListener('click', async (e) => {
            const qid = e.target.getAttribute('data-qid');
            await stopRecordingAndUpload(qid);
        });
    });
}

// -------------------- Timer --------------------

function startTimer(qid) {
    let timer = parseInt(document.getElementById('timerDuration').value) || 60;
    const display = document.getElementById(`timer-${qid}`);
    timers[qid] = setInterval(() => {
        display.textContent = `Time left: ${timer}s`;
        timer--;
        if (timer < 0) clearInterval(timers[qid]);
    }, 1000);
}

// -------------------- Text Answer --------------------

async function submitAnswer(qid, ans) {
    if (!ans.trim()) {
        document.getElementById(`fb-${qid}`).innerText = "Please type an answer.";
        return;
    }

    const res = await fetch('/api/responses/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCSRFToken() },
                            body: JSON.stringify({ session_id: sessionId, question_id: qid, answer: ans })
    });

    if (!res.ok) {
        document.getElementById(`fb-${qid}`).innerText = "Error submitting answer.";
        return;
    }

    const data = await res.json();
    console.log("SubmitResponse returned:", data);
    showFeedback(qid, data.feedback);

    if (!videoState[qid]) videoState[qid] = {};
    videoState[qid].responseId = data.response.id;

    if (timers[qid]) {
        clearInterval(timers[qid]);
    }
}

function showFeedback(qid, fb) {
    if (!fb) return;
    document.getElementById(`fb-${qid}`).innerHTML =
    `<span class="badge bg-info">Clarity: ${fb.clarity ?? fb.clarity_score}</span>
    <span class="badge bg-info">Confidence: ${fb.confidence ?? fb.confidence_score}</span>
    <span class="badge bg-info">Structure: ${fb.structure ?? fb.structure_score}</span>
    <span class="badge bg-info">Overall: ${fb.overall}</span>`;
}

// -------------------- Video --------------------

async function startCamera(qid) {
    const status = document.getElementById(`videoStatus-${qid}`);
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
        document.getElementById(`preview-${qid}`).srcObject = stream;
        videoState[qid] = { stream, recorder: null, chunks: [], responseId: videoState[qid]?.responseId || null };
        status.textContent = "Camera ready.";
        document.querySelector(`.startRec[data-qid="${qid}"]`).disabled = false;
        document.querySelector(`.stopRec[data-qid="${qid}"]`).disabled = true;
    } catch (err) {
        status.textContent = "Camera/mic access denied or unavailable.";
        console.error(err);
    }
}

function startRecording(qid) {
    const state = videoState[qid];
    const status = document.getElementById(`videoStatus-${qid}`);
    if (!state || !state.stream) { status.textContent = "Start the camera first."; return; }

    const recorder = new MediaRecorder(state.stream, { mimeType: 'video/webm' });
    state.recorder = recorder;
    state.chunks = [];

    recorder.ondataavailable = (e) => { if (e.data.size) state.chunks.push(e.data); };
    recorder.onstart = () => { status.textContent = "Recording..."; };
    recorder.onstop = () => {
        const blob = new Blob(state.chunks, { type: 'video/webm' });
        uploadVideo(qid, blob);
    };
    recorder.start();

    document.querySelector(`.startRec[data-qid="${qid}"]`).disabled = true;
    document.querySelector(`.stopRec[data-qid="${qid}"]`).disabled = false;
}

async function stopRecordingAndUpload(qid) {
    const state = videoState[qid];
    const status = document.getElementById(`videoStatus-${qid}`);
    if (!state || !state.recorder) {
        status.textContent = "No active recording.";
        return;
    }

    // Stop recorder and wait for chunks
    await new Promise(resolve => {
        state.recorder.onstop = resolve;
        state.recorder.stop();
    });

    const blob = new Blob(state.chunks, { type: 'video/webm' });
    status.textContent = "Uploading video...";
    await uploadVideo(qid, blob);

    status.textContent = "Video uploaded.";
    document.querySelector(`.startRec[data-qid="${qid}"]`).disabled = false;
    document.querySelector(`.stopRec[data-qid="${qid}"]`).disabled = true;
}

async function uploadVideo(qid, blob) {
    const responseId = videoState[qid]?.responseId;
    const status = document.getElementById(`videoStatus-${qid}`);
    console.log("Uploading video for qid", qid, "responseId", responseId);

    if (!responseId) {
        status.textContent = "Submit text answer first.";
        return;
    }

    const formData = new FormData();
    formData.append("video", blob, `response-${responseId}.webm`);
    formData.append("response", responseId);

    const res = await fetch("/api/upload_video/", {
        method: "POST",
        headers: { "X-CSRFToken": getCSRFToken() },
                            body: formData
    });

    if (!res.ok) {
        const err = await res.text();
        console.error("Video upload failed:", err);
        status.textContent = `Upload failed: ${err}`;
    } else {
        const result = await res.json();
        console.log("Video upload success:", result);

        const preview = document.getElementById(`preview-${qid}`);
        preview.srcObject = null;
        preview.src = result.video_url;
        preview.controls = true;
        preview.play();

        // Fetch video feedback
        try {
            const fbRes = await fetch(`/api/video_feedback/${result.id}/`);
            if (fbRes.ok) {
                const fb = await fbRes.json();
                console.log("Video feedback returned:", fb);
                status.innerHTML =
                `<span class="badge bg-info">Duration: ${fb.speech_duration ? fb.speech_duration.toFixed(1) + 's' : 'N/A'}</span>
                <span class="badge bg-info">WPM: ${fb.words_per_minute || 'N/A'}</span>
                <span class="badge bg-info">Pauses: ${fb.pauses || 0}</span>`;
            }
        } catch (err) {
            console.warn("Video feedback fetch failed:", err);
        }
    }
}

// -------------------- Report --------------------

async function viewReport(id) {
    const reportRes = await fetch(`/api/sessions/${id}/report/`);
    const data = await reportRes.json();

    // Chart rendering
    if (chartInstance) chartInstance.destroy();
    const ctx = document.getElementById('reportChart').getContext('2d');
    chartInstance = new Chart(ctx, {
        type: chartType,
        data: {
            labels: ['Clarity', 'Confidence', 'Structure'],
            datasets: [{
                label: 'Average Scores',
                data: [
                    clamp(data.averages.clarity),
                              clamp(data.averages.confidence),
                              clamp(data.averages.structure)
                ],
                backgroundColor: chartType === 'bar'
                ? ['#4caf50','#2196f3','#ff9800']
                : 'rgba(33,150,243,0.6)',
                              borderColor: chartType === 'radar' ? 'rgba(33,150,243,1)' : undefined,
                              borderWidth: chartType === 'radar' ? 2 : undefined
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: chartType === 'bar'
            ? { y: { beginAtZero: true, max: 1 } }
            : { r: { beginAtZero: true, max: 1 } },
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            let value = context.raw;
                            let percent = Math.round(value * 100);
                            return `${context.label}: ${percent}%`;
                        }
                    }
                }
            }
        }
    });

    // Improvement tips
    let tips = [];
    data.responses.forEach(r => {
        if (r.feedback && r.feedback.tips) {
            tips = tips.concat(r.feedback.tips);
        }
    });
    const uniqueTips = [...new Set(tips)];
    document.getElementById('reportTips').innerHTML =
    uniqueTips.length
    ? `<strong>Improvement Tips:</strong><br>${uniqueTips.join('<br>')}`
    : `<strong>Improvement Tips:</strong><br>No tips yet — submit some answers first.`;

    // Responses list
    let list = document.getElementById('reportList');
    if (!list) {
        list = document.createElement('div');
        list.id = 'reportList';
        list.style.marginTop = '12px';
        document.getElementById('content-report').appendChild(list);
    }
    list.innerHTML = '';
    data.responses.forEach((r, idx) => {
        const card = document.createElement('div');
        card.className = 'card p-3 mt-2 shadow-sm';

        // Sanitize user content to prevent XSS
        const safeQuestion = escapeHTML(r.question_text || '');
        const safeAnswer = escapeHTML(r.answer || '');

        card.innerHTML = `
        <div><strong>Q${idx+1}:</strong> ${safeQuestion}</div>
        <div><strong>Your answer:</strong> ${safeAnswer}</div>
        ${r.feedback ? `
            <div class="mt-2">
            <span class="badge bg-info">Clarity: ${Math.round(r.feedback.clarity_score * 100)}%</span>
            <span class="badge bg-info">Confidence: ${Math.round(r.feedback.confidence_score * 100)}%</span>
            <span class="badge bg-info">Structure: ${Math.round(r.feedback.structure_score * 100)}%</span>
            <span class="badge bg-info">Overall: ${Math.round(r.feedback.overall * 100)}%</span>
            </div>` : `<div class="badge bg-light">No feedback yet.</div>`}
            ${r.video_url ? `
                <video controls style="margin-top:8px; max-width:100%;">
                <source src="${r.video_url}" type="video/webm">
                </video>
                ${r.video_feedback ? `
                    <details class="mt-2">
                    <summary class="badge bg-light text-dark p-2">Video Analysis</summary>
                    <div class="p-2">
                    <strong>Transcript:</strong><br>
                    <pre style="white-space:pre-wrap;">${r.video_feedback.transcript || 'Not available'}</pre>
                    <strong>Duration:</strong> ${r.video_feedback.speech_duration || 0} seconds<br>
                    <strong>Words per Minute:</strong> ${r.video_feedback.words_per_minute || 0}<br>
                    <strong>Pauses:</strong> ${r.video_feedback.pauses || 0}<br>
                    <button class="btn btn-sm btn-outline-secondary mt-2"
                    onclick="downloadTranscript(${idx}, \`${r.video_feedback.transcript || ''}\`)">
                    ⬇️ Download Transcript
                    </button>
                    </div>
                    </details>` : `<div class="badge bg-light mt-2">No video analysis yet.</div>`}
                    ` : ``}
                    `;
                    list.appendChild(card);
    });

    switchTab('report');
    document.getElementById('toggleChart').disabled = false;

    // Badge update
    const badge = document.getElementById('chartTypeBadge');
    badge.textContent = chartType === 'bar' ? '📊 Bar Chart' : '🕸️ Radar Chart';
    badge.className = chartType === 'bar' ? 'badge bg-info active' : 'badge bg-success active';

    // Title with metadata
    const title = document.getElementById('currentReportTitle');
    const session = allSessions.find(s => s.id === id);
    if (session) {
        let dateStr = "";
        if (session.created_at) {
            dateStr = new Date(session.created_at).toLocaleString('en-IN', {
                day: '2-digit', month: 'short', year: 'numeric',
                hour: '2-digit', minute: '2-digit'
            });
        }
        title.textContent = `Session #${id} — ${session.role} (${session.seniority})${dateStr ? " — " + dateStr : ""}`;
    } else {
        title.textContent = `Session #${id} Report`;
    }
    title.className = 'report-title';

    // Resume download button in Report tab
    const resumeBtn = document.getElementById("resumeDownloadBtn");
    if (resumeBtn) {
        if (data.resume_file) {
            resumeBtn.href = data.resume_file;
            resumeBtn.classList.remove("d-none");
        } else {
            resumeBtn.classList.add("d-none");
        }
    }
}

// -------------------- History --------------------

let allSessions = []; // global cache

document.getElementById('tab-history').addEventListener('click', async () => {
    const res = await fetch('/api/sessions/');
    const sessions = await res.json(); // plain array now
    allSessions = sessions;

    console.log("Sessions JSON:", sessions);

    const list = document.getElementById('sessionsList');
    list.innerHTML = '';

    if (!sessions.length) {
        list.innerHTML = '<div class="badge">No past sessions found.</div>';
    } else {
        sessions.forEach(s => {
            const div = document.createElement('div');
            div.className = 'card p-3 mt-2 shadow-sm';

            const dateStr = s.created_at
            ? new Date(s.created_at).toLocaleString('en-IN', {
                day: '2-digit', month: 'short', year: 'numeric',
                hour: '2-digit', minute: '2-digit'
            })
            : "";

            div.innerHTML = `
            <div class="history-card d-flex justify-content-between align-items-center flex-wrap">
            <div class="session-info">
            <strong>Session #${s.id}</strong> — ${s.role} (${s.seniority})
            ${dateStr ? `<br><small class="text-muted">${dateStr}</small>` : ""}
            <div class="mt-2">
            ${s.resume_file ? `
                <span class="badge bg-success me-2" title="Resume available for this session">
                📄 Resume Uploaded
                </span>
                <a href="${s.resume_file}" class="btn btn-sm btn-outline-secondary" download>
                ⬇️ Download Resume
                </a>
                ` : `
                <span class="badge bg-secondary">No Resume</span>
                `}
                </div>
                </div>
                <button class="btn btn-sm btn-primary history-btn mt-2 mt-md-0" onclick="viewReport(${s.id})">
                View Report
                </button>
                </div>
                `;

                list.appendChild(div);
        });
    }

    switchTab('history');
});


// -------------------- Logout --------------------

document.getElementById('logoutBtn').addEventListener('click', async () => {
    try {
        const res = await fetch('/api/logout/', {
            method: 'POST',
            headers: { 'X-CSRFToken': getCSRFToken() }
        });

        if (res.ok) {
            // Frontend cleanup
            // Stop any active timers BEFORE clearing the object
            Object.values(timers).forEach(t => clearInterval(t));

            sessionId = null;
            latestSessionId = null;
            questions = [];
            timers = {};
            if (chartInstance) chartInstance.destroy();
            chartInstance = null;

            // Stop any active video streams
            Object.values(videoState).forEach(state => {
                if (state.stream) {
                    state.stream.getTracks().forEach(track => track.stop());
                }
            });
            Object.keys(videoState).forEach(k => delete videoState[k]);

            // Clear UI
            document.getElementById('sessionInfo').innerText = "";
            document.getElementById('questions').innerHTML = "";
            document.getElementById('reportTips').innerHTML = "";
            document.getElementById('reportList').innerHTML = "";
            document.getElementById('sessionsList').innerHTML = "";

            // Redirect to homepage/login
            window.location.href = "/";
        } else {
            alert("Logout failed. Please try again.");
            console.error("Logout error:", await res.text());
        }
    } catch (err) {
        console.error("Logout exception:", err);
        alert("Logout failed due to a network error.");
    }
    document.getElementById('toggleChart').disabled = true;
    const badge = document.getElementById('chartTypeBadge');
    badge.textContent = 'No Chart Loaded';
    badge.className = 'badge inactive';

    const title = document.getElementById('currentReportTitle');
    title.textContent = 'No Report Loaded';
    title.className = 'badge bg-secondary';
});


// ==========================================
// CHAT MODE - Conversational Interview
// ==========================================

const chat = {
    sessionId: null,
    currentQuestion: null,
    questionNumber: 0,
    totalQuestions: 0,
    isProcessing: false,
};

const chatMessages = document.getElementById('chatMessages');
const chatInput = document.getElementById('chatInput');
const chatSendBtn = document.getElementById('chatSendBtn');
const chatStartBtn = document.getElementById('chatStartBtn');
const chatMicBtn = document.getElementById('chatMicBtn');
const chatVoiceToggle = document.getElementById('chatVoiceToggle');
const chatVoiceStatus = document.getElementById('chatVoiceStatus');

// Voice state
const voice = {
    ttsEnabled: false,
    isListening: false,
    recognition: null,
};

// -------------------- Text-to-Speech (TTS) --------------------

function speakText(text) {
    if (!voice.ttsEnabled) return;
    // Cancel any ongoing speech
    window.speechSynthesis.cancel();

    // Clean HTML tags from text
    const cleanText = text.replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim();
    if (!cleanText) return;

    const utterance = new SpeechSynthesisUtterance(cleanText);
    utterance.rate = 0.95;
    utterance.pitch = 1.0;
    utterance.volume = 1.0;

    // Try to pick a good voice
    const voices = window.speechSynthesis.getVoices();
    const preferred = voices.find(v => v.name.includes('Google') && v.lang.startsWith('en'))
                    || voices.find(v => v.lang.startsWith('en-'));
    if (preferred) utterance.voice = preferred;

    window.speechSynthesis.speak(utterance);
}

// TTS toggle button
chatVoiceToggle.addEventListener('click', () => {
    voice.ttsEnabled = !voice.ttsEnabled;
    if (voice.ttsEnabled) {
        chatVoiceToggle.classList.remove('btn-outline-secondary');
        chatVoiceToggle.classList.add('btn-primary');
        chatVoiceToggle.innerHTML = '<i class="bi bi-volume-up-fill"></i>';
        chatVoiceStatus.textContent = '🔊 Voice ON';
        // Load voices
        window.speechSynthesis.getVoices();
    } else {
        window.speechSynthesis.cancel();
        chatVoiceToggle.classList.remove('btn-primary');
        chatVoiceToggle.classList.add('btn-outline-secondary');
        chatVoiceToggle.innerHTML = '<i class="bi bi-volume-mute-fill"></i>';
        chatVoiceStatus.textContent = '';
    }
});

// Load voices when available
if (window.speechSynthesis) {
    window.speechSynthesis.onvoiceschanged = () => window.speechSynthesis.getVoices();
}

// -------------------- Speech-to-Text (STT) --------------------

function initSpeechRecognition() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
        chatMicBtn.style.display = 'none';
        console.log('Speech recognition not supported');
        return;
    }

    voice.recognition = new SpeechRecognition();
    voice.recognition.continuous = true;
    voice.recognition.interimResults = true;
    voice.recognition.lang = 'en-US';

    let finalTranscript = '';

    voice.recognition.onstart = () => {
        voice.isListening = true;
        chatMicBtn.classList.remove('btn-outline-danger');
        chatMicBtn.classList.add('btn-danger', 'mic-recording');
        chatMicBtn.innerHTML = '<i class="bi bi-mic-fill"></i>';
        chatVoiceStatus.textContent = '🎤 Listening...';
        finalTranscript = chatInput.value;
    };

    voice.recognition.onresult = (event) => {
        let interimTranscript = '';
        for (let i = event.resultIndex; i < event.results.length; i++) {
            const transcript = event.results[i][0].transcript;
            if (event.results[i].isFinal) {
                finalTranscript += transcript + ' ';
            } else {
                interimTranscript += transcript;
            }
        }
        chatInput.value = finalTranscript + interimTranscript;
        // Update word count
        const words = chatInput.value.trim().split(/\s+/).filter(w => w.length > 0);
        document.getElementById('chatWordCount').textContent = `${words.length} word${words.length !== 1 ? 's' : ''}`;
    };

    voice.recognition.onend = () => {
        voice.isListening = false;
        chatMicBtn.classList.remove('btn-danger', 'mic-recording');
        chatMicBtn.classList.add('btn-outline-danger');
        chatMicBtn.innerHTML = '<i class="bi bi-mic-fill"></i>';
        chatVoiceStatus.textContent = '';
    };

    voice.recognition.onerror = (event) => {
        console.error('Speech recognition error:', event.error);
        voice.isListening = false;
        chatMicBtn.classList.remove('btn-danger', 'mic-recording');
        chatMicBtn.classList.add('btn-outline-danger');
        if (event.error === 'not-allowed') {
            chatVoiceStatus.textContent = '❌ Mic access denied';
        } else {
            chatVoiceStatus.textContent = '';
        }
    };
}

// Init speech recognition
initSpeechRecognition();

// Mic button click handler
chatMicBtn.addEventListener('click', () => {
    if (!voice.recognition) return;

    if (voice.isListening) {
        voice.recognition.stop();
    } else {
        voice.recognition.start();
    }
});

// -------------------- Chat Helpers --------------------

function chatScrollToBottom() {
    setTimeout(() => {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }, 100);
}

function chatUpdateProgress(answered, total) {
    chat.totalQuestions = total;
    const pct = total > 0 ? Math.round((answered / total) * 100) : 0;
    document.getElementById('chatProgressLabel').textContent = `Progress: ${answered} / ${total}`;
    document.getElementById('chatProgressPercent').textContent = `${pct}%`;
    document.getElementById('chatProgressBar').style.width = `${pct}%`;
}

function chatUpdateSessionScore(score) {
    const safeScore = Number.isFinite(score) ? Math.max(0, Math.min(100, Math.round(score))) : 0;
    document.getElementById('chatSessionScore').textContent = `Session Score: ${safeScore}%`;
}

function chatAddMessage(type, content) {
    // Remove welcome screen if present
    const welcome = chatMessages.querySelector('.chat-welcome');
    if (welcome) welcome.remove();

    const row = document.createElement('div');
    row.className = `chat-message-row ${type === 'user' ? 'user-row' : ''}`;

    const avatar = document.createElement('div');
    avatar.className = `chat-avatar ${type === 'user' ? 'chat-avatar-user' : 'chat-avatar-ai'}`;
    avatar.textContent = type === 'user' ? '👤' : '🤖';

    const bubble = document.createElement('div');
    bubble.className = `chat-bubble ${type}`;
    bubble.innerHTML = content;

    row.appendChild(avatar);
    row.appendChild(bubble);
    chatMessages.appendChild(row);
    chatScrollToBottom();
}

function chatShowTyping() {
    const typing = document.createElement('div');
    typing.className = 'chat-typing';
    typing.id = 'chatTypingIndicator';
    typing.innerHTML = `
        <div class="chat-avatar chat-avatar-ai">🤖</div>
        <div class="typing-dots"><span></span><span></span><span></span></div>
    `;
    chatMessages.appendChild(typing);
    chatScrollToBottom();
}

function chatHideTyping() {
    const typing = document.getElementById('chatTypingIndicator');
    if (typing) typing.remove();
}

function chatAddFeedback(feedback, tips) {
    const feedbackDiv = document.createElement('div');
    feedbackDiv.className = 'chat-feedback';

    const clarity = Math.round(feedback.clarity_score * 100);
    const confidence = Math.round(feedback.confidence_score * 100);
    const structure = Math.round(feedback.structure_score * 100);
    const overall = Math.round(feedback.overall * 100);

    let tipsHtml = '';
    if (tips && tips.length > 0) {
        tipsHtml = tips.map(t =>
            `<div class="chat-tip">
                <span class="chat-tip-icon">💡</span>
                <span>${escapeHTML(t)}</span>
            </div>`
        ).join('');
    }

    feedbackDiv.innerHTML = `
        <div class="chat-feedback-card">
            <div class="chat-feedback-title">📊 Your Feedback</div>
            <div class="chat-score-row">
                <span class="chat-score-pill clarity">Clarity: ${clarity}%</span>
                <span class="chat-score-pill confidence">Confidence: ${confidence}%</span>
                <span class="chat-score-pill structure">Structure: ${structure}%</span>
                <span class="chat-score-pill overall">Overall: ${overall}%</span>
            </div>
            ${tipsHtml ? `<div style="border-top:1px solid #eee; padding-top:8px; margin-top:4px;">${tipsHtml}</div>` : ''}
        </div>
    `;
    chatMessages.appendChild(feedbackDiv);
    chatScrollToBottom();
}

function chatAddAnswerReview(review) {
    if (!review) return;
    const verdict = escapeHTML(review.verdict || 'Partially Correct');
    const isCorrect = /excellent|correct|good/i.test(review.verdict || '');
    const score = Number.isFinite(review.score) ? Math.max(0, Math.min(100, Math.round(review.score))) : 0;
    const explanation = review.explanation ? `<div class="chat-tip"><span class="chat-tip-icon">🧠</span><span>${escapeHTML(review.explanation)}</span></div>` : '';
    const correction = review.correct_answer ? `<div class="chat-ai-correct"><strong>✅ Correct Answer:</strong> ${escapeHTML(review.correct_answer)}</div>` : '';

    const box = document.createElement('div');
    box.className = 'chat-feedback';
    box.innerHTML = `
        <div class="chat-feedback-card">
            <div class="chat-feedback-title">Answer Review</div>
            <div class="chat-score-row">
                <span class="chat-score-pill ${isCorrect ? 'clarity' : 'structure'}">${isCorrect ? 'Correct' : 'Wrong'}</span>
                <span class="chat-score-pill overall">Score: ${score}%</span>
                <span class="chat-score-pill confidence">${verdict}</span>
            </div>
            ${explanation}
            ${correction}
        </div>
    `;
    chatMessages.appendChild(box);
    chatScrollToBottom();
}

function chatShowSummary(summary) {
    const summaryDiv = document.createElement('div');
    summaryDiv.className = 'chat-summary-card';

    // Grade badge color
    const gradeColors = { 'A': '#22c55e', 'B': '#3b82f6', 'C': '#f59e0b', 'D': '#f97316', 'F': '#ef4444' };
    const gradeColor = gradeColors[summary.grade] || '#6b7280';

    // Verdict badge colors
    const verdictColors = {
        'Excellent': '#22c55e',
        'Correct': '#22c55e',
        'Good': '#3b82f6',
        'Partially Correct': '#f59e0b',
        'Needs Improvement': '#f59e0b',
        'Incorrect': '#ef4444',
        'Poor': '#ef4444',
    };

    const isAI = summary.ai_powered;

    // Build per-question results
    let questionsHtml = summary.items.map(item => {
        const vColor = verdictColors[item.verdict] || '#6b7280';
        const scores = item.scores || {};
        const clarity = scores.clarity_score ? Math.round(scores.clarity_score * 100) : 0;
        const confidence = scores.confidence_score ? Math.round(scores.confidence_score * 100) : 0;
        const structure = scores.structure_score ? Math.round(scores.structure_score * 100) : 0;

        // AI feedback section
        let aiFeedbackHtml = '';
        if (item.ai_feedback) {
            aiFeedbackHtml = `
                <div class="chat-ai-feedback">
                    <div class="chat-ai-explanation">
                        <span class="chat-ai-icon">🤖</span>
                        <span>${escapeHTML(item.ai_feedback.explanation)}</span>
                    </div>
                    ${item.ai_feedback.correct_answer ? `
                        <div class="chat-ai-correct">
                            <strong>✅ Ideal Answer:</strong> ${escapeHTML(item.ai_feedback.correct_answer)}
                        </div>
                    ` : ''}
                    ${item.ai_feedback.improvement ? `
                        <div class="chat-ai-improve">
                            <strong>💡 Tip:</strong> ${escapeHTML(item.ai_feedback.improvement)}
                        </div>
                    ` : ''}
                </div>
            `;
        }

        return `
            <div class="chat-summary-question">
                <div class="chat-summary-q-header">
                    <span class="chat-summary-q-num">Q${item.number}</span>
                    <span class="chat-summary-category" style="background: ${vColor}22; color: ${vColor};">${item.category}</span>
                    <span class="chat-summary-verdict" style="background: ${vColor}; color: white;">${item.verdict} — ${item.overall_pct}%</span>
                </div>
                <div class="chat-summary-q-text">${escapeHTML(item.question)}</div>
                <div class="chat-summary-q-answer"><strong>Your answer:</strong> ${escapeHTML(item.answer.substring(0, 250))}${item.answer.length > 250 ? '...' : ''}</div>
                ${aiFeedbackHtml}
                <div class="chat-summary-scores">
                    <span class="chat-score-mini">📏 Clarity: ${clarity}%</span>
                    <span class="chat-score-mini">💪 Confidence: ${confidence}%</span>
                    <span class="chat-score-mini">🏗️ Structure: ${structure}%</span>
                </div>
            </div>
        `;
    }).join('');

    // Build tips
    let tipsHtml = '';
    if (summary.tips && summary.tips.length > 0) {
        tipsHtml = `
            <div class="chat-summary-tips">
                <div class="chat-summary-tips-title">${isAI ? '🤖' : '💡'} ${isAI ? 'AI Recommendations' : 'How to Improve'}</div>
                ${summary.tips.map(t => `<div class="chat-summary-tip-item">• ${escapeHTML(t)}</div>`).join('')}
            </div>
        `;
    }

    summaryDiv.innerHTML = `
        <div class="chat-summary-header">
            <div>
                <h4>📋 Interview Results</h4>
                ${isAI ? '<div class="chat-ai-badge">🤖 AI-Powered Evaluation</div>' : ''}
            </div>
            <div class="chat-summary-grade" style="background: ${gradeColor};">
                <div class="chat-summary-grade-letter">${summary.grade}</div>
                <div class="chat-summary-grade-label">${summary.grade_label}</div>
            </div>
        </div>
        <div class="chat-summary-overall">
            <div class="chat-summary-overall-bar">
                <div class="chat-summary-overall-fill" style="width: ${summary.overall_score}%; background: ${gradeColor};"></div>
            </div>
            <div class="chat-summary-overall-text">Overall Score: <strong>${summary.overall_score}%</strong></div>
        </div>
        <div class="chat-summary-questions">
            ${questionsHtml}
        </div>
        ${tipsHtml}
        <div class="chat-summary-actions">
            <button class="btn btn-primary btn-sm" onclick="viewReport(${chat.sessionId}); switchTab('report');">📊 View Full Report</button>
        </div>
    `;

    chatMessages.appendChild(summaryDiv);
    chatScrollToBottom();
}

function chatAskQuestion(question) {
    chat.currentQuestion = question;
    chat.questionNumber++;

    const categoryClass = question.category || 'technical';
    const content = `
        <div class="chat-question-label">Question ${chat.questionNumber} of ${chat.totalQuestions}</div>
        <div class="chat-category-badge ${categoryClass}">${question.category}</div>
        <div>${escapeHTML(question.text)}</div>
    `;
    chatAddMessage('ai', content);

    // Read question aloud if TTS is enabled
    speakText(`Question ${chat.questionNumber}. ${question.text}`);
}

function chatSetInputEnabled(enabled) {
    chatInput.disabled = !enabled;
    chatSendBtn.disabled = !enabled;
    chatMicBtn.disabled = !enabled;
    if (enabled) {
        chatInput.focus();
        chatInput.placeholder = 'Type your answer or click 🎤 to speak...';
    } else {
        chatInput.placeholder = 'Waiting...';
        // Stop listening if mic was active
        if (voice.isListening && voice.recognition) {
            voice.recognition.stop();
        }
    }
}

// -------------------- Chat Start --------------------

chatStartBtn.addEventListener('click', async () => {
    const role = document.getElementById('chatRole').value;
    const seniority = document.getElementById('chatSeniority').value;
    const questionCount = Math.max(1, Math.min(25, parseInt(document.getElementById('chatQuestionCount').value || '10', 10)));

    chatStartBtn.disabled = true;
    chatStartBtn.textContent = 'Starting...';

    // Reset chat state
    chat.sessionId = null;
    chat.currentQuestion = null;
    chat.questionNumber = 0;
    chat.totalQuestions = 0;
    chatMessages.innerHTML = '';

    try {
        // Create session
        const res = await fetch('/api/sessions/start/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCSRFToken() },
            body: JSON.stringify({ role, seniority, question_count: questionCount })
        });

        if (!res.ok) {
            let errorMsg = '❌ Failed to start session. Please make sure you are logged in.';
            try {
                const raw = await res.text();
                if (res.status === 403) {
                    errorMsg = '❌ Session start blocked (403). Please refresh the page once and try again.';
                } else if (raw) {
                    errorMsg = `❌ Failed to start session (${res.status}).`;
                }
            } catch (e) {
                console.warn('Failed to parse start-session error:', e);
            }
            chatAddMessage('ai', errorMsg);
            return;
        }

        const data = await res.json();
        chat.sessionId = data.id;
        latestSessionId = data.id;
        chatUpdateSessionScore(0);

        document.getElementById('chatStatus').textContent = `Interview in progress — ${role}`;

        // Greeting message
        chatAddMessage('ai', `
            <strong>Welcome!</strong> I'm your AI interviewer today. 👋<br><br>
            We'll be conducting a <strong>${escapeHTML(role)}</strong> interview at the <strong>${escapeHTML(seniority)}</strong> level.<br><br>
            Total questions: <strong>${data.question_count}</strong> (max 25).<br><br>
            I'll ask you questions one at a time. Take your time to answer each one thoroughly. Let's begin!
        `);

        // Fetch first question with a typing delay
        chatShowTyping();
        await new Promise(r => setTimeout(r, 1500));
        chatHideTyping();

        const qRes = await fetch(`/api/chat/next/${chat.sessionId}/`);
        let qData = null;
        if (qRes.ok) {
            try {
                qData = await qRes.json();
            } catch (e) {
                console.warn("Failed to parse /api/chat/next JSON:", e);
            }
        } else {
            console.warn("chat/next failed with status:", qRes.status);
        }

        if (qData && !qData.done && qData.question) {
            chatUpdateProgress(qData.progress?.answered ?? 0, qData.progress?.total ?? questionCount);
            chatUpdateSessionScore(qData.session_score ?? 0);
            chatAskQuestion(qData.question);
            chatSetInputEnabled(true);
        } else {
            // Fallback path: use direct question list so interview can still start.
            const fallbackRes = await fetch(`/api/questions/?role=${encodeURIComponent(role)}&seniority=${encodeURIComponent(seniority)}&count=${encodeURIComponent(questionCount)}`);
            if (!fallbackRes.ok) {
                chatAddMessage('ai', `❌ Could not load questions (${fallbackRes.status}). Please try again.`);
                return;
            }
            const fallbackQs = await fallbackRes.json();
            if (!Array.isArray(fallbackQs) || !fallbackQs.length) {
                chatAddMessage('ai', '❌ No questions are available for this role/level yet.');
                return;
            }
            chatUpdateProgress(0, fallbackQs.length);
            chatUpdateSessionScore(0);
            chatAskQuestion(fallbackQs[0]);
            chatSetInputEnabled(true);
        }

    } catch (err) {
        console.error('Chat start error:', err);
        chatAddMessage('ai', '❌ Something went wrong. Please try again.');
    } finally {
        chatStartBtn.disabled = false;
        chatStartBtn.textContent = 'Start Interview';
    }
});

// -------------------- Chat Submit --------------------

async function chatSubmitAnswer() {
    const answer = chatInput.value.trim();
    if (!answer || !chat.currentQuestion || chat.isProcessing) return;

    // Stop any ongoing speech or mic recording
    window.speechSynthesis.cancel();
    if (voice.isListening && voice.recognition) {
        voice.recognition.stop();
    }
    chat.isProcessing = true;
    chatSetInputEnabled(false);

    // Show user message
    chatAddMessage('user', escapeHTML(answer));
    chatInput.value = '';
    document.getElementById('chatWordCount').textContent = '0 words';

    // Show typing indicator
    chatShowTyping();

    try {
        const res = await fetch('/api/chat/submit/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCSRFToken() },
            body: JSON.stringify({
                session_id: chat.sessionId,
                question_id: chat.currentQuestion.id,
                answer: answer
            })
        });

        // Realistic delay for feedback
        await new Promise(r => setTimeout(r, 1200));
        chatHideTyping();

        if (!res.ok) {
            chatAddMessage('ai', '❌ Error processing your answer. Please try again.');
            chatSetInputEnabled(true);
            chat.isProcessing = false;
            return;
        }

        const data = await res.json();

        // Update progress + score
        chatUpdateProgress(data.progress.answered, data.progress.total);
        chatUpdateSessionScore(data.session_score);

        // Show per-answer review: correct/wrong + ideal answer
        chatAddAnswerReview(data.answer_review);

        if (data.done) {
            // Interview complete — show brief message
            chatAddMessage('ai', `✅ Answer received. That was the last question!`);
            console.log('[CHAT DEBUG] Interview done. data.summary:', data.summary);
            console.log('[CHAT DEBUG] Full data:', JSON.stringify(data).substring(0, 500));

            await new Promise(r => setTimeout(r, 800));
            chatShowTyping();
            await new Promise(r => setTimeout(r, 1500));
            chatHideTyping();

            chatAddMessage('ai', `
                <strong>🎉 Interview Complete!</strong><br><br>
                You've answered all <strong>${data.progress.answered}</strong> questions.<br>
                Let me compile your results...
            `);

            // Show full summary with scores and verdicts
            await new Promise(r => setTimeout(r, 1000));
            chatShowTyping();
            await new Promise(r => setTimeout(r, 1500));
            chatHideTyping();

            if (data.summary) {
                console.log('[CHAT DEBUG] Calling chatShowSummary with', data.summary.total_questions, 'items');
                try {
                    chatShowSummary(data.summary);
                    console.log('[CHAT DEBUG] chatShowSummary completed');
                } catch(e) {
                    console.error('[CHAT DEBUG] chatShowSummary ERROR:', e);
                    chatAddMessage('ai', `📊 Summary available — click View Report for details.`);
                }
            } else {
                console.log('[CHAT DEBUG] No summary in response!');
                chatAddMessage('ai', '📊 Your interview is complete! Click the Report tab to see your results.');
            }

            chatSetInputEnabled(false);
            document.getElementById('chatStatus').textContent = 'Interview completed ✅';
        } else {
            // Brief acknowledgment + next question
            chatAddMessage('ai', `✅ Answer received. Let's move on to the next question.`);

            await new Promise(r => setTimeout(r, 600));
            chatShowTyping();
            await new Promise(r => setTimeout(r, 1000));
            chatHideTyping();

            chatAskQuestion(data.next_question);
            chatSetInputEnabled(true);
        }

    } catch (err) {
        console.error('Chat submit error:', err);
        chatHideTyping();
        chatAddMessage('ai', '❌ Network error. Please check your connection and try again.');
        chatSetInputEnabled(true);
    } finally {
        chat.isProcessing = false;
    }
}

// -------------------- Chat Event Listeners --------------------

chatSendBtn.addEventListener('click', chatSubmitAnswer);

chatInput.addEventListener('keydown', (e) => {
    if (e.ctrlKey && e.key === 'Enter') {
        e.preventDefault();
        chatSubmitAnswer();
    }
});

// Live word count
chatInput.addEventListener('input', () => {
    const words = chatInput.value.trim().split(/\s+/).filter(w => w.length > 0);
    document.getElementById('chatWordCount').textContent = `${words.length} word${words.length !== 1 ? 's' : ''}`;
});

// Live video controls
document.getElementById('liveCamBtn')?.addEventListener('click', initLiveCamera);
document.getElementById('liveRecBtn')?.addEventListener('click', startLiveRecording);
document.getElementById('liveStopBtn')?.addEventListener('click', stopLiveRecordingAndUpload);
document.getElementById('liveSubmitBtn')?.addEventListener('click', submitLiveAnswer);
