// Main Application Logic for AIPPro Interview System

// Initialize the application
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

function initializeApp() {
    setupEventListeners();
    setupFileUploadHandlers();
    setupAudioRecorder();
    loadInitialData();
    
    // Check system health on startup
    checkSystemHealth();
    
    // Show auth modal if user is not logged in
    setTimeout(() => {
        if (!authManager.getIsLoggedIn()) {
            showAuthModal('login');
        }
    }, 1000);
}

// Event Listeners Setup
function setupEventListeners() {
    // Navigation
    document.querySelectorAll('.nav-link').forEach(link => {
        link.addEventListener('click', handleNavigation);
    });

    // Form submissions
    document.getElementById('text-form').addEventListener('submit', handleTextFormSubmit);
    document.getElementById('files-form').addEventListener('submit', handleFilesFormSubmit);

    // Interview controls
    document.getElementById('start-liveness')?.addEventListener('click', handleLivenessCheck);
    document.getElementById('skip-liveness')?.addEventListener('click', handleSkipLivenessCheck);
    document.getElementById('start-interview')?.addEventListener('click', handleStartInterview);
    document.getElementById('start-recording')?.addEventListener('click', handleStartRecording);
    document.getElementById('stop-recording')?.addEventListener('click', handleStopRecording);
    document.getElementById('submit-answer')?.addEventListener('click', handleSubmitAnswer);
    document.getElementById('finish-interview')?.addEventListener('click', handleFinishInterview);

    // Results actions
    document.getElementById('download-transcript')?.addEventListener('click', handleDownloadTranscript);

    // Sessions filters
    document.getElementById('status-filter')?.addEventListener('change', loadSessions);
    document.getElementById('limit-filter')?.addEventListener('change', loadSessions);
}

// File Upload Handlers
function setupFileUploadHandlers() {
    const fileInputs = document.querySelectorAll('input[type="file"]');
    fileInputs.forEach(input => {
        input.addEventListener('change', function(e) {
            const file = e.target.files[0];
            if (file) {
                updateFileUploadDisplay(input, file);
            }
        });
    });
}

function updateFileUploadDisplay(input, file) {
    const uploadDiv = input.closest('.file-upload');
    const textDiv = uploadDiv.querySelector('.file-upload-text');
    
    textDiv.innerHTML = `
        <i class="fas fa-file-alt"></i>
        <span>${file.name} (${Utils.formatBytes(file.size)})</span>
    `;
    uploadDiv.style.borderColor = '#28a745';
    uploadDiv.style.backgroundColor = '#f8fff8';
}

// Audio Recorder Setup
function setupAudioRecorder() {
    AppState.audioRecorder = new AudioRecorder();
}

// Navigation Handler
function handleNavigation(e) {
    e.preventDefault();
    const targetPage = e.target.getAttribute('href').substring(1);
    showPage(targetPage);
}

// Page Navigation
function showPage(pageId) {
    // Update navigation
    document.querySelectorAll('.nav-link').forEach(link => {
        link.classList.remove('active');
    });
    
    const activeLink = document.querySelector(`a[href="#${pageId}"]`);
    if (activeLink) {
        activeLink.classList.add('active');
    }

    // Update pages
    document.querySelectorAll('.page').forEach(page => {
        page.classList.remove('active');
    });
    
    const targetPage = document.getElementById(pageId);
    if (targetPage) {
        targetPage.classList.add('active');
        AppState.currentPage = pageId;
        
        // Load page-specific data
        loadPageData(pageId);
    }
}

function loadPageData(pageId) {
    switch(pageId) {
        case 'sessions':
            loadSessions();
            break;
        case 'database':
            loadDatabaseStats();
            break;
        case 'system':
            loadSystemHealth();
            break;
    }
}

// Upload Form Handlers
function showUploadForm() {
    showPage('upload');
}

function showTab(tabName) {
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });
    
    document.querySelector(`button[onclick="showTab('${tabName}')"]`).classList.add('active');
    document.getElementById(`${tabName}-tab`).classList.add('active');
}

async function handleTextFormSubmit(e) {
    e.preventDefault();
    const formData = new FormData(e.target);
    const jobDescription = formData.get('job_description');
    const resume = formData.get('resume');
    
    if (!jobDescription || !resume) {
        ToastManager.error('Please fill in both job description and resume');
        return;
    }
    
    await prepareInterview(jobDescription, resume);
}

async function handleFilesFormSubmit(e) {
    e.preventDefault();
    const formData = new FormData(e.target);
    const jdFile = formData.get('jd_file');
    const resumeFile = formData.get('resume_file');
    
    if (!jdFile || !resumeFile) {
        ToastManager.error('Please select both job description and resume files');
        return;
    }
    
    // Validate file types
    if (!validateFileTypes(jdFile, resumeFile)) {
        return;
    }
    
    await prepareInterviewFiles(jdFile, resumeFile);
}

function validateFileTypes(jdFile, resumeFile) {
    const allowedJdTypes = ['application/pdf', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'text/plain'];
    const allowedResumeTypes = ['application/pdf'];
    
    if (!allowedJdTypes.includes(jdFile.type)) {
        ToastManager.error('Job description must be PDF, DOC, DOCX, or TXT');
        return false;
    }
    
    if (!allowedResumeTypes.includes(resumeFile.type)) {
        ToastManager.error('Resume must be PDF');
        return false;
    }
    
    return true;
}

// Interview Preparation
async function prepareInterview(jobDescription, resume) {
    try {
        LoadingOverlay.show('Preparing interview...');
        
        // Show parsing message after initial preparation
        setTimeout(() => {
            LoadingOverlay.updateMessage('Parsing student details, will take a minute...');
        }, 1000);
        
        const response = await api.prepareInterview(jobDescription, resume);
        
        AppState.currentSession = response.session_id;
        AppState.totalQuestions = response.questions.length;
        AppState.currentQuestion = 1;
        
        displayInterviewSession(response);
        showPage('interview');
        
        ToastManager.success('Interview prepared successfully!');
    } catch (error) {
        ToastManager.error(`Failed to prepare interview: ${error.message}`);
        console.error('Interview preparation error:', error);
    } finally {
        LoadingOverlay.hide();
    }
}

async function prepareInterviewFiles(jdFile, resumeFile) {
    try {
        LoadingOverlay.show('Processing files and preparing interview...');
        
        // Show parsing message after initial preparation
        setTimeout(() => {
            LoadingOverlay.updateMessage('Parsing student details, will take a minute...');
        }, 1000);
        
        const response = await api.prepareInterviewFiles(jdFile, resumeFile);
        
        AppState.currentSession = response.session_id;
        AppState.totalQuestions = response.questions.length;
        AppState.currentQuestion = 1;
        
        displayInterviewSession(response);
        showPage('interview');
        
        ToastManager.success('Interview prepared successfully!');
    } catch (error) {
        ToastManager.error(`Failed to prepare interview: ${error.message}`);
        console.error('Interview preparation error:', error);
    } finally {
        LoadingOverlay.hide();
    }
}

function displayInterviewSession(sessionData) {
    document.getElementById('session-id-display').textContent = `Session ID: ${sessionData.session_id}`;
    document.getElementById('interview-status').textContent = 'Status: Prepared';
    
    // Load available cameras for liveness check
    loadCameraDevices();
    
    // Update candidate info
    const candidateDetails = document.getElementById('candidate-details');
    const candidateEmail = sessionData.candidate_email && sessionData.candidate_email.trim() !== '' 
        ? sessionData.candidate_email 
        : 'N/A';
    
    candidateDetails.innerHTML = `
        <p><strong>Name:</strong> ${sessionData.candidate_name}</p>
        <p><strong>Email:</strong> ${candidateEmail}</p>
        <p><strong>Position:</strong> ${sessionData.job_title}</p>
    `;
    
    // Store candidate info in AppState for global access
    AppState.candidateName = sessionData.candidate_name;
    AppState.candidateEmail = candidateEmail;
    
    // Update progress
    const progressDiv = document.getElementById('question-progress');
    progressDiv.innerHTML = `
        <div class="progress-bar">
            <div class="progress-fill" style="width: 0%"></div>
        </div>
        <p>Question 1 of ${sessionData.questions.length}</p>
    `;
    
    // Store questions for later use
    AppState.sessionQuestions = sessionData.questions;
    
    // Show first question
    displayQuestion(sessionData.questions[0]);
}

function displayQuestion(question) {
    document.getElementById('question-number').textContent = AppState.currentQuestion;
    
    // Handle both string questions and object questions
    const questionText = typeof question === 'string' ? question : question.question_text;
    document.getElementById('question-text').textContent = questionText;
    
    // Update progress
    const progress = ((AppState.currentQuestion - 1) / AppState.totalQuestions) * 100;
    document.querySelector('.progress-fill').style.width = `${progress}%`;
    document.querySelector('#question-progress p').textContent = `Question ${AppState.currentQuestion} of ${AppState.totalQuestions}`;
}

// Camera Selection
async function loadCameraDevices() {
    try {
        const devices = await navigator.mediaDevices.enumerateDevices();
        const videoDevices = devices.filter(device => device.kind === 'videoinput');
        
        const cameraSelect = document.getElementById('camera-select');
        cameraSelect.innerHTML = '';
        
        if (videoDevices.length === 0) {
            cameraSelect.innerHTML = '<option value="">No cameras found</option>';
            return;
        }
        
        videoDevices.forEach((device, index) => {
            const option = document.createElement('option');
            option.value = index;
            option.textContent = device.label || `Camera ${index + 1}`;
            cameraSelect.appendChild(option);
        });
        
        // Set default to first camera
        if (videoDevices.length > 0) {
            cameraSelect.value = '0';
        }
        
    } catch (error) {
        console.error('Error loading cameras:', error);
        const cameraSelect = document.getElementById('camera-select');
        cameraSelect.innerHTML = '<option value="">Error loading cameras</option>';
    }
}

// Liveness Check
async function handleLivenessCheck() {
    try {
        LoadingOverlay.show('Performing liveness check...');
        
        // Get selected camera index
        const cameraSelect = document.getElementById('camera-select');
        const selectedCameraIndex = parseInt(cameraSelect.value) || 0;
        
        const response = await api.verifyLiveness(10, selectedCameraIndex, false);
        
        const resultDiv = document.getElementById('liveness-result');
        
        if (response.success || response.liveness_passed) {
            resultDiv.innerHTML = `
                <div class="alert alert-success">
                    <i class="fas fa-check-circle"></i>
                    Liveness check passed! You may proceed with the interview.
                </div>
            `;
            
            // Show start interview button
            document.getElementById('start-interview').style.display = 'inline-flex';
            
            ToastManager.success('Liveness check passed!');
        } else {
            resultDiv.innerHTML = `
                <div class="alert alert-error">
                    <i class="fas fa-exclamation-circle"></i>
                    Liveness check failed. Please try again.
                </div>
            `;
            
            ToastManager.error('Liveness check failed. Please try again.');
        }
        
        resultDiv.classList.add('show');
        
    } catch (error) {
        document.getElementById('liveness-result').innerHTML = `
            <div class="alert alert-error">
                <i class="fas fa-exclamation-circle"></i>
                Error during liveness check: ${error.message}
            </div>
        `;
        
        ToastManager.error(`Liveness check error: ${error.message}`);
    } finally {
        LoadingOverlay.hide();
    }
}

// Skip Liveness Check (TEMP)
function handleSkipLivenessCheck() {
    const resultDiv = document.getElementById('liveness-result');
    
    resultDiv.innerHTML = `
        <div class="alert alert-warning">
            <i class="fas fa-exclamation-triangle"></i>
            Liveness check skipped for development/testing purposes.
        </div>
    `;
    
    // Hide liveness section and show interview content
    document.getElementById('liveness-check').style.display = 'none';
    document.getElementById('interview-content').style.display = 'block';
    document.getElementById('start-interview').style.display = 'inline-block';
    
    ToastManager.info('Liveness check skipped - proceeding to interview');
}

// Load and display current question with TTS
async function loadCurrentQuestion() {
    try {
        // Get current question from session questions
        if (!AppState.sessionQuestions || AppState.sessionQuestions.length === 0) {
            ToastManager.error('No questions available for this interview');
            return;
        }
        
        const currentQuestionIndex = AppState.currentQuestion - 1;
        const question = AppState.sessionQuestions[currentQuestionIndex];
        
        if (!question) {
            ToastManager.error('Current question not found');
            return;
        }
        
        // Display the question
        displayQuestion(question);
        
        // Play TTS for the question
        await playQuestionTTS(question);
        
    } catch (error) {
        console.error('Error loading current question:', error);
        ToastManager.error(`Failed to load question: ${error.message}`);
    }
}

// Play TTS for a question
async function playQuestionTTS(question) {
    try {
        // Handle both string questions and object questions
        const questionText = typeof question === 'string' ? question : question.question_text;
        
        if (!questionText) {
            console.warn('No question text available for TTS');
            return;
        }
        
        // Add question number prefix
        const fullText = `Question ${AppState.currentQuestion}. ${questionText}`;
        
        // Call TTS API
        const response = await api.speakText(fullText, 'neutral');
        
        if (response.message) {
            console.log('TTS generated successfully:', response.provider);
            
            // Add TTS control to UI
            addTTSControls(questionText);
        }
        
    } catch (error) {
        console.error('TTS error:', error);
        ToastManager.warning(`TTS not available: ${error.message}`);
    }
}

// Add TTS controls to the question section
function addTTSControls(questionText) {
    const questionSection = document.querySelector('.question-section');
    
    // Remove existing TTS controls if any
    const existingControls = questionSection.querySelector('.tts-controls');
    if (existingControls) {
        existingControls.remove();
    }
    
    // Create TTS controls
    const ttsControls = document.createElement('div');
    ttsControls.className = 'tts-controls';
    ttsControls.innerHTML = `
        <button class="btn btn-secondary" onclick="playQuestionTTS('${questionText.replace(/'/g, "\\'")}')">
            <i class="fas fa-volume-up"></i> Repeat Question
        </button>
    `;
    
    questionSection.appendChild(ttsControls);
}

// Display follow-up question with TTS
async function displayFollowUpQuestion(followUpText) {
    try {
        AppState.isFollowUpMode = true;
        
        // Create descriptive follow-up label
        const followUpLabel = getFollowUpLabel(AppState.currentQuestion, AppState.currentFollowUpNumber);
        
        // Display the follow-up question
        document.getElementById('question-number').textContent = followUpLabel;
        document.getElementById('question-text').textContent = followUpText;
        
        // Play TTS for the follow-up question with proper numbering
        const ttsText = `${followUpLabel}. ${followUpText}`;
        await playFollowUpTTS(ttsText);
        
        // Clear follow-up state after displaying
        AppState.hasFollowUp = false;
        AppState.followUpQuestion = null;
        
    } catch (error) {
        console.error('Error displaying follow-up question:', error);
        ToastManager.error(`Failed to display follow-up question: ${error.message}`);
    }
}

// Generate follow-up label based on question and follow-up number
function getFollowUpLabel(questionNumber, followUpNumber) {
    const ordinals = ['First', 'Second', 'Third', 'Fourth', 'Fifth'];
    const ordinal = ordinals[followUpNumber - 1] || `${followUpNumber}th`;
    return `${ordinal} follow-up for question ${questionNumber}`;
}

// Play TTS for follow-up questions
async function playFollowUpTTS(ttsText) {
    try {
        // Call TTS API with follow-up text
        const response = await api.speakText(ttsText, 'neutral');
        
        if (response.message) {
            console.log('Follow-up TTS generated successfully:', response.provider);
            
            // Add TTS control to UI for follow-up
            addFollowUpTTSControls(ttsText);
        }
        
    } catch (error) {
        console.error('Follow-up TTS error:', error);
        ToastManager.warning(`Follow-up TTS not available: ${error.message}`);
    }
}

// Add TTS controls for follow-up questions
function addFollowUpTTSControls(ttsText) {
    const questionSection = document.querySelector('.question-section');
    
    // Remove existing TTS controls if any
    const existingControls = questionSection.querySelector('.tts-controls');
    if (existingControls) {
        existingControls.remove();
    }
    
    // Create TTS controls for follow-up
    const ttsControls = document.createElement('div');
    ttsControls.className = 'tts-controls';
    ttsControls.innerHTML = `
        <button class="btn btn-secondary" onclick="playFollowUpTTS('${ttsText.replace(/'/g, "\\'")}')">
            <i class="fas fa-volume-up"></i> Repeat Follow-up
        </button>
    `;
    
    questionSection.appendChild(ttsControls);
}

// Interview Controls
async function handleStartInterview() {
    try {
        LoadingOverlay.show('Starting interview...');
        
        const response = await api.startInterview(AppState.currentSession);
        
        AppState.interviewStarted = true;
        
        // Hide liveness section and show interview content
        document.getElementById('liveness-check').style.display = 'none';
        document.getElementById('interview-content').style.display = 'block';
        document.getElementById('start-interview').style.display = 'none';
        
        // Update status
        document.getElementById('interview-status').textContent = 'Status: In Progress';
        
        // Load first question and play TTS, but keep loading overlay until TTS completes
        LoadingOverlay.show('Loading first question...');
        await loadCurrentQuestion();
        
        ToastManager.success('Interview started successfully!');
        
    } catch (error) {
        ToastManager.error(`Failed to start interview: ${error.message}`);
    } finally {
        LoadingOverlay.hide();
    }
}

async function handleStartRecording() {
    try {
        // Initialize audio recorder if not already done
        if (!AppState.audioRecorder.mediaRecorder) {
            await AppState.audioRecorder.initialize();
        }
        
        // Start recording
        AppState.audioRecorder.start();
        AppState.recordingState = 'recording';
        AppState.recordingStartTime = Date.now();
        
        // Update UI
        document.getElementById('start-recording').disabled = true;
        document.getElementById('stop-recording').disabled = false;
        document.getElementById('submit-answer').disabled = true;
        
        const statusDiv = document.getElementById('recording-status');
        statusDiv.textContent = 'Recording...';
        statusDiv.className = 'recording-status recording';
        
        // Start timer
        startRecordingTimer();
        
        ToastManager.info('Recording started');
        
    } catch (error) {
        ToastManager.error(`Failed to start recording: ${error.message}`);
        console.error('Recording start error:', error);
    }
}

async function handleStopRecording() {
    try {
        const audioBlob = await AppState.audioRecorder.stop();
        AppState.recordingState = 'ready';
        AppState.recordedAudio = audioBlob;
        
        // Update UI
        document.getElementById('start-recording').disabled = false;
        document.getElementById('stop-recording').disabled = true;
        document.getElementById('submit-answer').disabled = false;
        
        const statusDiv = document.getElementById('recording-status');
        statusDiv.textContent = 'Recording ready to submit';
        statusDiv.className = 'recording-status ready';
        
        // Stop timer
        stopRecordingTimer();
        
        ToastManager.success('Recording stopped. Ready to submit.');
        
    } catch (error) {
        ToastManager.error(`Failed to stop recording: ${error.message}`);
        console.error('Recording stop error:', error);
    }
}

async function handleSubmitAnswer() {
    if (!AppState.recordedAudio) {
        ToastManager.error('No recording to submit');
        return;
    }
    
    try {
        LoadingOverlay.show('Processing your answer...');
        
        // Always send integer question number for backend validation
        const response = await api.recordAnswer(
            AppState.currentSession,
            AppState.currentQuestion,
            AppState.recordedAudio
        );
        
        displayResponse(response);
        
        // Check if there's a follow-up question
        if (AppState.hasFollowUp && AppState.followUpQuestion) {
            // Display follow-up question
            setTimeout(async () => {
                await displayFollowUpQuestion(AppState.followUpQuestion);
                resetRecordingInterface();
            }, 3000);
        } else {
            // No more follow-ups, move to next main question or finish
            if (AppState.isFollowUpMode) {
                // Reset follow-up mode and move to next question
                AppState.isFollowUpMode = false;
                ToastManager.info('Follow-ups completed for this question.');
            }
            
            // Move to next main question or finish
            if (AppState.currentQuestion < AppState.totalQuestions) {
                setTimeout(async () => {
                    AppState.currentQuestion++;
                    AppState.currentFollowUpNumber = 0; // Reset follow-up counter for new question
                    await loadCurrentQuestion();
                    resetRecordingInterface();
                }, 3000);
            } else {
                // Interview complete
                document.getElementById('finish-interview').style.display = 'inline-flex';
                ToastManager.success('Interview completed! You can now view results.');
            }
        }
        
    } catch (error) {
        ToastManager.error(`Failed to submit answer: ${error.message}`);
    } finally {
        LoadingOverlay.hide();
    }
}

function displayResponse(response) {
    const responseSection = document.getElementById('response-section');
    responseSection.style.display = 'block';
    
    document.getElementById('transcription').textContent = response.transcription;
    
    const gradeDisplay = document.getElementById('grade-display');
    // Handle both integer grade and object grade formats
    if (typeof response.grade === 'number') {
        gradeDisplay.innerHTML = `
            <span class="grade-score">${response.grade}/10</span>
            <span class="grade-category">Grade</span>
        `;
    } else {
        gradeDisplay.innerHTML = `
            <span class="grade-score">${response.grade.grade}/${response.grade.max_grade}</span>
            <span class="grade-category">${response.grade.grade_category}</span>
        `;
    }
    
    const feedbackDiv = document.getElementById('feedback');
    // Handle both integer grade and object grade formats
    if (typeof response.grade === 'number') {
        feedbackDiv.innerHTML = 'Grade recorded successfully';
    } else {
        feedbackDiv.innerHTML = response.grade.feedback || 'No feedback available';
    }
    
    // Handle follow-up questions
    if (response.follow_up_question) {
        AppState.hasFollowUp = true;
        AppState.followUpQuestion = response.follow_up_question;
        AppState.currentFollowUpNumber++; // Increment follow-up counter
        ToastManager.info(`Follow-up question ${AppState.currentFollowUpNumber} generated`);
    } else {
        AppState.hasFollowUp = false;
        AppState.followUpQuestion = null;
        // Don't reset counter here - will be reset when moving to next question
    }
}

function resetRecordingInterface() {
    document.getElementById('response-section').style.display = 'none';
    document.getElementById('recording-status').textContent = '';
    document.getElementById('recording-timer').textContent = '00:00';
    document.getElementById('start-recording').disabled = false;
    document.getElementById('stop-recording').disabled = true;
    document.getElementById('submit-answer').disabled = true;
    
    AppState.recordedAudio = null;
    AppState.recordingState = 'idle';
}

function startRecordingTimer() {
    let seconds = 0;
    AppState.recordingTimer = setInterval(() => {
        seconds++;
        document.getElementById('recording-timer').textContent = DateTimeUtils.formatTimer(seconds);
    }, 1000);
}

function stopRecordingTimer() {
    if (AppState.recordingTimer) {
        clearInterval(AppState.recordingTimer);
        AppState.recordingTimer = null;
    }
}

async function handleFinishInterview() {
    try {
        LoadingOverlay.show('Finalizing interview...');
        
        const response = await api.getInterviewResults(AppState.currentSession);
        
        displayResults(response);
        showPage('results');
        
        ToastManager.success('Interview completed successfully!');
        
    } catch (error) {
        ToastManager.error(`Failed to get interview results: ${error.message}`);
    } finally {
        LoadingOverlay.hide();
    }
}

function displayResults(results) {
    document.getElementById('overall-score').textContent = `${results.average_grade.toFixed(1)}/10`;
    document.getElementById('interview-status-result').innerHTML = `
        <div>Status: Completed</div>
        <div>Candidate: ${results.candidate_name}</div>
        <div>Position: ${results.job_title}</div>
    `;

    // Performance comment
    document.getElementById('performance-comment').innerHTML = results.overall_comment || 'No overall comment available';

    // Question-wise grades
    const questionGrades = document.getElementById('question-grades');
    questionGrades.innerHTML = '';

    if (results.question_response_pairs && results.question_response_pairs.length > 0) {
        results.question_response_pairs.forEach((pair, index) => {
            const gradeItem = document.createElement('div');
            gradeItem.className = 'question-grade-item';
            gradeItem.innerHTML = `
                <div>
                    <strong>Question ${index + 1}:</strong>
                    <span>${pair.question}</span>
                </div>
                <div class="grade-score" style="color: ${Utils.getScoreColor(pair.final_grade, 10)}">
                    ${pair.final_grade}/10
                </div>
            `;
            questionGrades.appendChild(gradeItem);
        });
    }

    // Transcript
    document.getElementById('full-transcript').innerHTML = results.transcript || 'No transcript available';
}

async function handleDownloadTranscript() {
    try {
        const response = await api.downloadTranscript(AppState.currentSession);
        
        const blob = new Blob([response], { type: 'text/plain' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `interview_transcript_${AppState.currentSession}.txt`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        
        ToastManager.success('Transcript downloaded successfully!');
        
    } catch (error) {
        ToastManager.error(`Failed to download transcript: ${error.message}`);
    }
}

// Sessions Management
async function loadSessions() {
    try {
        LoadingOverlay.show('Loading sessions...');
        
        const statusFilter = document.getElementById('status-filter')?.value || '';
        const limit = parseInt(document.getElementById('limit-filter')?.value || '50');
        
        const response = await api.getAllSessions(limit, AppState.currentOffset, statusFilter || null);
        
        AppState.sessionsData = response.sessions;
        AppState.totalSessions = response.total_count;
        
        displaySessions(response.sessions);
        updateSessionsPagination(response);
        
    } catch (error) {
        ToastManager.error(`Failed to load sessions: ${error.message}`);
    } finally {
        LoadingOverlay.hide();
    }
}

function displaySessions(sessions) {
    const tableContainer = document.getElementById('sessions-table');
    
    if (sessions.length === 0) {
        tableContainer.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-clipboard-list empty-state-icon"></i>
                <h3 class="empty-state-title">No Sessions Found</h3>
                <p class="empty-state-description">No interview sessions match your current filters.</p>
            </div>
        `;
        return;
    }
    
    const columns = [
        { key: 'session_id', title: 'Session ID' },
        { 
            key: 'candidate_name', 
            title: 'Candidate',
            render: (name, session) => `
                <a href="#" onclick="viewCandidateInfo('${session.session_id}'); return false;" class="candidate-link">
                    ${name}
                </a>
            `
        },
        { key: 'candidate_email', title: 'Email' },
        { key: 'job_title', title: 'Position' },
        { 
            key: 'status', 
            title: 'Status',
            render: (status) => TableRenderer.renderStatusBadge(status)
        },
        { key: 'session_mode', title: 'Mode' },
        { 
            key: 'started_at', 
            title: 'Started',
            render: (date) => date ? DateTimeUtils.formatDate(date) : 'N/A'
        },
        { 
            key: 'duration_seconds', 
            title: 'Duration',
            render: (duration) => duration ? DateTimeUtils.formatDuration(duration) : 'N/A'
        },
        {
            key: 'actions',
            title: 'Actions',
            render: (_, session) => `
                <button class="btn btn-sm btn-primary" onclick="viewSessionDetails('${session.session_id}')">
                    <i class="fas fa-eye"></i> View
                </button>
            `
        }
    ];
    
    const table = TableRenderer.createTable(sessions, columns);
    tableContainer.innerHTML = '';
    tableContainer.appendChild(table);
}

function updateSessionsPagination(response) {
    const paginationDiv = document.getElementById('sessions-pagination');
    const totalPages = Math.ceil(response.total_count / response.limit);
    const currentPage = Math.floor(response.offset / response.limit) + 1;
    
    let paginationHTML = '';
    
    // Previous button
    if (currentPage > 1) {
        paginationHTML += `<button class="pagination-item" onclick="goToPage(${currentPage - 1})">Previous</button>`;
    }
    
    // Page numbers
    for (let i = Math.max(1, currentPage - 2); i <= Math.min(totalPages, currentPage + 2); i++) {
        const activeClass = i === currentPage ? 'active' : '';
        paginationHTML += `<button class="pagination-item ${activeClass}" onclick="goToPage(${i})">${i}</button>`;
    }
    
    // Next button
    if (currentPage < totalPages) {
        paginationHTML += `<button class="pagination-item" onclick="goToPage(${currentPage + 1})">Next</button>`;
    }
    
    paginationDiv.innerHTML = paginationHTML;
}

function goToPage(page) {
    const limit = parseInt(document.getElementById('limit-filter')?.value || '50');
    AppState.currentOffset = (page - 1) * limit;
    loadSessions();
}

async function viewSessionDetails(sessionId) {
    try {
        LoadingOverlay.show('Loading session details...');
        
        const response = await api.getInterviewResults(sessionId);
        
        AppState.currentSession = sessionId;
        displayResults(response);
        showPage('results');
        
    } catch (error) {
        ToastManager.error(`Failed to load session details: ${error.message}`);
    } finally {
        LoadingOverlay.hide();
    }
}

async function viewCandidateInfo(sessionId) {
    try {
        LoadingOverlay.show('Loading candidate information...');
        
        const response = await api.getCandidateInfo(sessionId);
        
        displayCandidateInfo(response);
        showPage('candidate-info');
        
    } catch (error) {
        ToastManager.error(`Failed to load candidate information: ${error.message}`);
    } finally {
        LoadingOverlay.hide();
    }
}

function displayCandidateInfo(resumeData) {
    const content = document.getElementById('candidate-info-content');
    
    // Handle both direct data and wrapped data
    const data = resumeData.data || resumeData;
    
    const personalInfo = data.personal_info || {};
    const education = data.education || [];
    const experience = data.experience || [];
    const projects = data.projects || [];
    const skills = data.skills || {};
    const achievements = data.achievements || [];
    const languages = data.languages || [];
    const certifications = data.certifications || [];
    
    content.innerHTML = `
        <div class="candidate-profile">
            <!-- Personal Information -->
            <div class="profile-section">
                <h3><i class="fas fa-user"></i> Personal Information</h3>
                <div class="profile-grid">
                    <div class="profile-item">
                        <span class="profile-label">Name:</span>
                        <span class="profile-value">${personalInfo.name || 'N/A'}</span>
                    </div>
                    <div class="profile-item">
                        <span class="profile-label">Email:</span>
                        <span class="profile-value">${personalInfo.email || 'N/A'}</span>
                    </div>
                    <div class="profile-item">
                        <span class="profile-label">Phone:</span>
                        <span class="profile-value">${personalInfo.phone || 'N/A'}</span>
                    </div>
                    <div class="profile-item">
                        <span class="profile-label">Location:</span>
                        <span class="profile-value">${personalInfo.location || 'N/A'}</span>
                    </div>
                    ${personalInfo.linkedin ? `
                        <div class="profile-item">
                            <span class="profile-label">LinkedIn:</span>
                            <span class="profile-value"><a href="${personalInfo.linkedin}" target="_blank">${personalInfo.linkedin}</a></span>
                        </div>
                    ` : ''}
                    ${personalInfo.github ? `
                        <div class="profile-item">
                            <span class="profile-label">GitHub:</span>
                            <span class="profile-value"><a href="${personalInfo.github}" target="_blank">${personalInfo.github}</a></span>
                        </div>
                    ` : ''}
                    ${personalInfo.portfolio ? `
                        <div class="profile-item">
                            <span class="profile-label">Portfolio:</span>
                            <span class="profile-value"><a href="${personalInfo.portfolio}" target="_blank">${personalInfo.portfolio}</a></span>
                        </div>
                    ` : ''}
                </div>
            </div>

            <!-- Summary -->
            ${data.summary ? `
                <div class="profile-section">
                    <h3><i class="fas fa-align-left"></i> Professional Summary</h3>
                    <p class="profile-summary">${data.summary}</p>
                </div>
            ` : ''}

            <!-- Education -->
            ${education.length > 0 ? `
                <div class="profile-section">
                    <h3><i class="fas fa-graduation-cap"></i> Education</h3>
                    ${education.map(edu => `
                        <div class="education-item">
                            <h4>${edu.degree || ''} ${edu.field ? `in ${edu.field}` : ''}</h4>
                            <p class="institution">${edu.institution || ''}</p>
                            <p class="edu-details">
                                ${edu.duration || ''} 
                                ${edu.location ? `• ${edu.location}` : ''}
                                ${edu.gpa ? `• GPA: ${edu.gpa}` : ''}
                            </p>
                        </div>
                    `).join('')}
                </div>
            ` : ''}

            <!-- Experience -->
            ${experience.length > 0 ? `
                <div class="profile-section">
                    <h3><i class="fas fa-briefcase"></i> Work Experience</h3>
                    ${experience.map(exp => `
                        <div class="experience-item">
                            <h4>${exp.position || ''}</h4>
                            <p class="company">${exp.company || ''} ${exp.location ? `• ${exp.location}` : ''}</p>
                            <p class="duration">${exp.duration || ''}</p>
                            ${exp.description ? `<div class="description">${exp.description.replace(/\n/g, '<br>')}</div>` : ''}
                        </div>
                    `).join('')}
                </div>
            ` : ''}

            <!-- Projects -->
            ${projects.length > 0 ? `
                <div class="profile-section">
                    <h3><i class="fas fa-project-diagram"></i> Projects</h3>
                    ${projects.map(project => `
                        <div class="project-item">
                            <h4>${project.name || ''}</h4>
                            <p class="technologies">${project.technologies || ''}</p>
                            ${project.description ? `<div class="description">${project.description.replace(/\n/g, '<br>')}</div>` : ''}
                        </div>
                    `).join('')}
                </div>
            ` : ''}

            <!-- Skills -->
            <div class="profile-section">
                <h3><i class="fas fa-tools"></i> Technical Skills</h3>
                <div class="skills-container">
                    ${skills.programming_languages ? `
                        <div class="skill-category">
                            <h4>Programming Languages</h4>
                            <div class="skill-tags">
                                ${skills.programming_languages.map(skill => `<span class="skill-tag">${skill}</span>`).join('')}
                            </div>
                        </div>
                    ` : ''}
                    ${skills.frameworks ? `
                        <div class="skill-category">
                            <h4>Frameworks & Libraries</h4>
                            <div class="skill-tags">
                                ${skills.frameworks.map(skill => `<span class="skill-tag">${skill}</span>`).join('')}
                            </div>
                        </div>
                    ` : ''}
                    ${skills.databases ? `
                        <div class="skill-category">
                            <h4>Databases</h4>
                            <div class="skill-tags">
                                ${skills.databases.map(skill => `<span class="skill-tag">${skill}</span>`).join('')}
                            </div>
                        </div>
                    ` : ''}
                    ${skills.cloud_platforms ? `
                        <div class="skill-category">
                            <h4>Cloud Platforms</h4>
                            <div class="skill-tags">
                                ${skills.cloud_platforms.map(skill => `<span class="skill-tag">${skill}</span>`).join('')}
                            </div>
                        </div>
                    ` : ''}
                    ${skills.tools ? `
                        <div class="skill-category">
                            <h4>Tools</h4>
                            <div class="skill-tags">
                                ${skills.tools.map(skill => `<span class="skill-tag">${skill}</span>`).join('')}
                            </div>
                        </div>
                    ` : ''}
                    ${skills.other_technical ? `
                        <div class="skill-category">
                            <h4>Other Skills</h4>
                            <div class="skill-tags">
                                ${skills.other_technical.map(skill => `<span class="skill-tag">${skill}</span>`).join('')}
                            </div>
                        </div>
                    ` : ''}
                </div>
            </div>

            <!-- Achievements -->
            ${achievements.length > 0 ? `
                <div class="profile-section">
                    <h3><i class="fas fa-trophy"></i> Achievements</h3>
                    <ul class="achievements-list">
                        ${achievements.map(achievement => `<li>${achievement}</li>`).join('')}
                    </ul>
                </div>
            ` : ''}

            <!-- Languages -->
            ${languages.length > 0 ? `
                <div class="profile-section">
                    <h3><i class="fas fa-language"></i> Languages</h3>
                    <div class="languages-grid">
                        ${languages.map(lang => `
                            <div class="language-item">
                                <span class="language-name">${lang.language || ''}</span>
                                <span class="language-proficiency">${lang.proficiency || ''}</span>
                            </div>
                        `).join('')}
                    </div>
                </div>
            ` : ''}

            <!-- Certifications -->
            ${certifications && certifications.length > 0 ? `
                <div class="profile-section">
                    <h3><i class="fas fa-certificate"></i> Certifications</h3>
                    <div class="certifications-container">
                        ${certifications.map(cert => {
                            if (typeof cert === 'string') {
                                return `<div class="certification-item"><p>${cert}</p></div>`;
                            } else if (typeof cert === 'object' && cert !== null) {
                                // Handle object certification
                                const certName = cert.name || 'Unknown Certification';
                                const certIssuer = cert.issuer || '';
                                const certDate = cert.date || '';
                                const certExpiry = cert.expiry || '';
                                const certId = cert.credential_id || '';
                                const certUrl = cert.url || '';
                                
                                return `
                                    <div class="certification-item">
                                        <h4>${certName}</h4>
                                        ${certIssuer ? `<p class="cert-issuer">${certIssuer}</p>` : ''}
                                        ${certDate ? `<p class="cert-date">${certDate}${certExpiry ? ` - ${certExpiry}` : ''}</p>` : ''}
                                        ${certId ? `<p class="cert-id">Credential ID: ${certId}</p>` : ''}
                                        ${certUrl ? `<p class="cert-link"><a href="${certUrl}" target="_blank">View Certificate</a></p>` : ''}
                                    </div>
                                `;
                            } else {
                                // Fallback for unexpected format
                                return `<div class="certification-item"><p>${String(cert)}</p></div>`;
                            }
                        }).join('')}
                    </div>
                </div>
            ` : ''}
        </div>
    `;
}

// Database Management
async function loadDatabaseStats() {
    try {
        LoadingOverlay.show('Loading database statistics...');
        
        const response = await api.getDatabaseStats();
        
        const statsContent = document.getElementById('database-stats-content');
        statsContent.innerHTML = `
            <div class="stat-card">
                <h4>Standard Questions</h4>
                <div class="stat-value">${response.standard_questions_count}</div>
            </div>
            <div class="stat-card">
                <h4>Candidate Responses</h4>
                <div class="stat-value">${response.candidate_responses_count}</div>
            </div>
            <div class="stat-card">
                <h4>Storage Size</h4>
                <div class="stat-value">${response.storage_size_mb} MB</div>
            </div>
            <div class="stat-card">
                <h4>Collections</h4>
                <div class="stat-value">${response.collections.length}</div>
            </div>
        `;
        
    } catch (error) {
        ToastManager.error(`Failed to load database stats: ${error.message}`);
    } finally {
        LoadingOverlay.hide();
    }
}

// System Health
async function loadSystemHealth() {
    try {
        LoadingOverlay.show('Checking system health...');
        
        const response = await api.getSystemHealth();
        
        displaySystemHealth(response);
        
        // Also load system info when system page loads
        loadSystemInfo(response);
        
    } catch (error) {
        ToastManager.error(`Failed to load system health: ${error.message}`);
    } finally {
        LoadingOverlay.hide();
    }
}

async function loadSystemInfo(healthData) {
    try {
        // Load both system info and system config
        const [infoResponse, configResponse] = await Promise.all([
            api.getSystemInfo(),
            api.getSystemConfig()
        ]);
        
        displaySystemInfo(infoResponse, configResponse, healthData);
    } catch (error) {
        ToastManager.error(`Failed to load system info: ${error.message}`);
    }
}

function displaySystemHealth(health) {
    const healthContent = document.getElementById('system-health-content');
    
    const healthItems = [
        { name: 'Database', status: health.database },
        { name: 'Audio System', status: health.audio },
        { name: 'TTS Service', status: health.tts },
        { name: 'Parsely Service', status: health.parsely },
        { name: 'LLM Provider', status: health.llm_provider }
    ];
    
    healthContent.innerHTML = healthItems.map(item => {
        // Convert boolean to appropriate status string
        let statusText, statusClass;
        if (typeof item.status === 'boolean') {
            statusText = item.status ? 'Healthy' : 'Unhealthy';
            statusClass = item.status ? 'healthy' : 'unhealthy';
        } else {
            statusText = Utils.capitalizeFirst(String(item.status));
            statusClass = item.status === 'healthy' ? 'healthy' : 'unhealthy';
        }
        
        return `
            <div class="health-item">
                <span>${item.name}</span>
                <span class="health-status ${statusClass}">${statusText}</span>
            </div>
        `;
    }).join('');
}

function displaySystemInfo(info, config, healthData) {
    const infoContent = document.getElementById('system-info-content');
    
    if (!info && !config) {
        infoContent.innerHTML = '<p>No system information available</p>';
        return;
    }
    
    // Get Parsely provider from health data
    let parselyProvider = 'Unknown';
    if (healthData?.details?.parsely?.available_parsers) {
        const parsers = healthData.details.parsely.available_parsers;
        if (Array.isArray(parsers) && parsers.length > 0) {
            // Extract parser types that are available
            const availableParsers = parsers
                .filter(parser => parser.available === true)
                .map(parser => parser.type);
            parselyProvider = availableParsers.length > 0 ? availableParsers.join(', ') : 'None available';
        } else if (typeof parsers === 'string') {
            parselyProvider = parsers;
        }
    }
    
    const infoItems = [
        { name: 'API Name', value: info?.name || 'AIPPro Interview System' },
        { name: 'API Version', value: info?.version || config?.api_version || '1.0.0' },
        { name: 'Description', value: info?.description || 'AI-powered interview system' },
        { name: 'Available Endpoints', value: info?.endpoints_count || 'Unknown' },
        { name: 'Documentation', value: info?.documentation_url || '/docs' },
        { name: 'LLM Provider', value: config?.models?.llm_provider || 'Unknown' },
        { name: 'LLM Model', value: config?.models?.llm_model || 'Unknown' },
        { name: 'Whisper Model', value: config?.models?.whisper || 'Unknown' },
        { name: 'Embedding Model', value: config?.models?.embedding || 'Unknown' },
        { name: 'Parsely Provider', value: parselyProvider },
        { name: 'Audio Sample Rate', value: config?.audio?.sample_rate ? `${config.audio.sample_rate}Hz` : 'Unknown' },
        { name: 'Audio Temp File', value: config?.audio?.temp_file || 'Unknown' },
        { name: 'Default Questions', value: config?.interview?.questions || 'Unknown' },
        { name: 'Interview Mode', value: config?.interview?.mode || 'Unknown' },
        { name: 'Multi Voice', value: config?.interview?.multi_voice ? 'Enabled' : 'Disabled' },
        { name: 'Grade Range', value: config?.grading?.range || 'Unknown' },
        { name: 'Default Grade', value: config?.grading?.default || 'Unknown' },
        { name: 'High Quality Threshold', value: config?.grading?.high_quality || 'Unknown' },
        { name: 'Resources Directory', value: config?.directories?.resources || 'Unknown' },
        { name: 'Output Directory', value: config?.directories?.output || 'Unknown' },
        { name: 'Database Directory', value: config?.directories?.database || 'Unknown' }
    ];
    
    infoContent.innerHTML = infoItems.map(item => `
        <div class="info-item">
            <span class="info-label">${item.name}:</span>
            <span class="info-value">${item.value}</span>
        </div>
    `).join('');
}

async function checkSystemHealth() {
    try {
        const response = await api.getSystemHealth();
        
        if (response.status !== 'healthy') {
            ToastManager.warning('System health check detected issues. Please check the System page for details.');
        }
        
    } catch (error) {
        ToastManager.error('Failed to check system health');
    }
}

// Utility Functions
function loadInitialData() {
    // Load any initial data needed for the application
    if (AppState.currentPage === 'home') {
        // Check for any active sessions
        loadActiveSessions();
    }
}

async function loadActiveSessions() {
    try {
        const response = await api.getActiveSessions();
        
        if (response.active_sessions && response.active_sessions.length > 0) {
            ToastManager.info(`You have ${response.active_sessions.length} active session(s)`);
        }
        
    } catch (error) {
        console.error('Failed to load active sessions:', error);
    }
}

// Database utility functions
async function showQuestionBank() {
    try {
        LoadingOverlay.show('Loading question bank...');
        
        const response = await api.getQuestionBankStats();
        
        const content = document.getElementById('database-content');
        content.innerHTML = `
            <h4>Question Bank Statistics</h4>
            <p>Total Questions: ${response.total_questions}</p>
            <p>Job Roles: ${response.job_roles}</p>
            <pre>${JSON.stringify(response.questions_by_role, null, 2)}</pre>
        `;
        
    } catch (error) {
        ToastManager.error(`Failed to load question bank: ${error.message}`);
    } finally {
        LoadingOverlay.hide();
    }
}

async function showAddQuestions() {
    const content = document.getElementById('database-content');
    content.innerHTML = `
        <h4>Add Questions to Bank</h4>
        <form id="add-questions-form">
            <div class="form-group">
                <label>Job Title</label>
                <input type="text" id="job-title" required>
            </div>
            <div class="form-group">
                <label>Questions (one per line)</label>
                <textarea id="questions-text" rows="10" required></textarea>
            </div>
            <button type="submit" class="btn btn-primary">Add Questions</button>
        </form>
    `;
    
    document.getElementById('add-questions-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const jobTitle = document.getElementById('job-title').value;
        const questionsText = document.getElementById('questions-text').value;
        const questions = questionsText.split('\n').filter(q => q.trim().length > 0);
        
        try {
            LoadingOverlay.show('Adding questions...');
            
            await api.addQuestionsToBank(jobTitle, questions);
            
            ToastManager.success('Questions added successfully!');
            showQuestionBank();
            
        } catch (error) {
            ToastManager.error(`Failed to add questions: ${error.message}`);
        } finally {
            LoadingOverlay.hide();
        }
    });
}

async function showSimilarResponses() {
    const content = document.getElementById('database-content');
    content.innerHTML = `
        <h4>Find Similar Responses</h4>
        <form id="similar-responses-form">
            <div class="form-group">
                <label>Response Text</label>
                <textarea id="response-text" rows="5" required></textarea>
            </div>
            <div class="form-group">
                <label>Minimum Grade</label>
                <input type="number" id="min-grade" min="0" max="10" value="0">
            </div>
            <button type="submit" class="btn btn-primary">Find Similar</button>
        </form>
        <div id="similar-responses-results"></div>
    `;
    
    document.getElementById('similar-responses-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const responseText = document.getElementById('response-text').value;
        const minGrade = parseInt(document.getElementById('min-grade').value);
        
        try {
            LoadingOverlay.show('Finding similar responses...');
            
            const response = await api.findSimilarResponses(responseText, minGrade);
            
            const resultsDiv = document.getElementById('similar-responses-results');
            resultsDiv.innerHTML = `
                <h5>Found ${response.total_found} similar responses</h5>
                ${response.similar_responses.map(item => `
                    <div class="card" style="margin-bottom: 1rem;">
                        <div class="card-body">
                            <p><strong>Grade:</strong> ${item.grade}</p>
                            <p><strong>Candidate:</strong> ${item.candidate_id}</p>
                            <p><strong>Response:</strong> ${item.response}</p>
                            ${item.question ? `<p><strong>Question:</strong> ${item.question}</p>` : ''}
                        </div>
                    </div>
                `).join('')}
            `;
            
        } catch (error) {
            ToastManager.error(`Failed to find similar responses: ${error.message}`);
        } finally {
            LoadingOverlay.hide();
        }
    });
}

async function showSimilarCandidates() {
    const content = document.getElementById('database-content');
    content.innerHTML = `
        <h4>Find Similar Candidates</h4>
        <form id="similar-candidates-form">
            <div class="form-group">
                <label>Combined Responses</label>
                <textarea id="combined-responses" rows="10" required placeholder="Enter combined responses from a candidate..."></textarea>
            </div>
            <button type="submit" class="btn btn-primary">Find Similar</button>
        </form>
        <div id="similar-candidates-results"></div>
    `;
    
    document.getElementById('similar-candidates-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const combinedResponses = document.getElementById('combined-responses').value;
        
        try {
            LoadingOverlay.show('Finding similar candidates...');
            
            const response = await api.findSimilarCandidates(combinedResponses);
            
            const resultsDiv = document.getElementById('similar-candidates-results');
            resultsDiv.innerHTML = `
                <h5>Found ${response.total_found} similar candidates</h5>
                ${response.similar_candidates.map(candidate => `
                    <div class="card" style="margin-bottom: 1rem;">
                        <div class="card-body">
                            <p><strong>Candidate ID:</strong> ${candidate.candidate_id}</p>
                            <p><strong>Name:</strong> ${candidate.candidate_name || 'N/A'}</p>
                            <p><strong>Similarity Score:</strong> ${candidate.similarity_score}</p>
                            <p><strong>Average Grade:</strong> ${candidate.average_grade || 'N/A'}</p>
                        </div>
                    </div>
                `).join('')}
            `;
            
        } catch (error) {
            ToastManager.error(`Failed to find similar candidates: ${error.message}`);
        } finally {
            LoadingOverlay.hide();
        }
    });
}

async function exportData() {
    try {
        LoadingOverlay.show('Exporting data...');
        
        const response = await api.exportData();
        
        Utils.downloadJSON(response, `aippro_export_${new Date().toISOString().split('T')[0]}.json`);
        
        ToastManager.success('Data exported successfully!');
        
    } catch (error) {
        ToastManager.error(`Failed to export data: ${error.message}`);
    } finally {
        LoadingOverlay.hide();
    }
}

async function cleanupOldData() {
    if (!confirm('Are you sure you want to cleanup old data? This action cannot be undone.')) {
        return;
    }
    
    try {
        LoadingOverlay.show('Cleaning up old data...');
        
        await api.cleanupOldData(30);
        
        ToastManager.success('Old data cleaned up successfully!');
        loadDatabaseStats();
        
    } catch (error) {
        ToastManager.error(`Failed to cleanup old data: ${error.message}`);
    } finally {
        LoadingOverlay.hide();
    }
}

// System utilities
async function testAudio() {
    try {
        LoadingOverlay.show('Testing audio...');
        
        const response = await api.testAudio();
        
        const content = document.getElementById('system-content');
        content.innerHTML = `
            <h4>Audio Test Results</h4>
            <div class="alert ${response.audio_working ? 'alert-success' : 'alert-error'}">
                <strong>Status:</strong> ${response.audio_working ? 'Working' : 'Not Working'}
            </div>
            <p><strong>Message:</strong> ${response.message}</p>
            <p><strong>Detected Level:</strong> ${response.detected_level}</p>
        `;
        
    } catch (error) {
        ToastManager.error(`Failed to test audio: ${error.message}`);
    } finally {
        LoadingOverlay.hide();
    }
}

async function showAudioDevices() {
    try {
        LoadingOverlay.show('Loading audio devices...');
        
        const response = await api.getAudioDevices();
        
        const content = document.getElementById('system-content');
        content.innerHTML = `
            <h4>Audio Devices</h4>
            <p><strong>Default Device:</strong> ${response.default_device || 'None'}</p>
            <p><strong>Total Devices:</strong> ${response.total_devices}</p>
            <h5>Input Devices:</h5>
            <ul>
                ${response.input_devices.map(device => `
                    <li>
                        <strong>Device ${device.device_id}:</strong> ${device.name}<br>
                        <small>Channels: ${device.channels}, Sample Rate: ${device.sample_rate}Hz</small>
                    </li>
                `).join('')}
            </ul>
        `;
        
    } catch (error) {
        ToastManager.error(`Failed to load audio devices: ${error.message}`);
    } finally {
        LoadingOverlay.hide();
    }
}

async function showMemoryUsage() {
    try {
        LoadingOverlay.show('Loading memory usage...');
        
        const response = await api.getMemoryUsage();
        
        const content = document.getElementById('system-content');
        content.innerHTML = `
            <h4>Memory Usage</h4>
            <div class="stat-card">
                <h5>Memory Usage</h5>
                <div class="stat-value">${response.memory_usage_mb} MB</div>
            </div>
            <div class="stat-card">
                <h5>Active Sessions</h5>
                <div class="stat-value">${response.active_sessions}</div>
            </div>
            <div class="stat-card">
                <h5>Model Status</h5>
                <div class="stat-value">${response.model_status}</div>
            </div>
        `;
        
    } catch (error) {
        ToastManager.error(`Failed to load memory usage: ${error.message}`);
    } finally {
        LoadingOverlay.hide();
    }
}

async function cleanupSessions() {
    if (!confirm('Are you sure you want to cleanup sessions? This will terminate all active sessions.')) {
        return;
    }
    
    try {
        LoadingOverlay.show('Cleaning up sessions...');
        
        const response = await api.cleanupSessions(true);
        
        ToastManager.success(`Cleaned up ${response.cleaned_sessions} sessions`);
        
        if (response.failed_cleanups > 0) {
            ToastManager.warning(`${response.failed_cleanups} sessions failed to cleanup`);
        }
        
        showMemoryUsage();
        
    } catch (error) {
        ToastManager.error(`Failed to cleanup sessions: ${error.message}`);
    } finally {
        LoadingOverlay.hide();
    }
}

// Make functions globally available
window.showPage = showPage;
window.showUploadForm = showUploadForm;
window.showTab = showTab;
window.loadSessions = loadSessions;
window.loadDatabaseStats = loadDatabaseStats;
window.loadSystemHealth = loadSystemHealth;
window.goToPage = goToPage;
window.viewSessionDetails = viewSessionDetails;
window.viewCandidateInfo = viewCandidateInfo;
window.showQuestionBank = showQuestionBank;
window.showAddQuestions = showAddQuestions;
window.showSimilarResponses = showSimilarResponses;
window.showSimilarCandidates = showSimilarCandidates;
window.exportData = exportData;
window.cleanupOldData = cleanupOldData;
window.testAudio = testAudio;
window.showAudioDevices = showAudioDevices;
window.showMemoryUsage = showMemoryUsage;
window.cleanupSessions = cleanupSessions;