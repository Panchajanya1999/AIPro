// API Client for AIPPro Interview System
class APIClient {
    constructor() {
        this.baseURL = 'http://127.0.0.1:8000/api/v1';
        this.timeout = 300000; // 5 minutes
    }

    // Helper method to make HTTP requests
    async request(method, endpoint, data = null, isFormData = false) {
        const url = `${this.baseURL}${endpoint}`;
        
        const options = {
            method,
            headers: {},
        };

        // Set appropriate headers and body based on data type
        if (data) {
            if (isFormData) {
                options.body = data;
                // Don't set Content-Type header for FormData, let browser set it
            } else {
                options.headers['Content-Type'] = 'application/json';
                options.body = JSON.stringify(data);
            }
        }

        try {
            const response = await fetch(url, options);
            
            // Handle different response types
            const contentType = response.headers.get('content-type');
            let responseData;
            
            if (contentType && contentType.includes('application/json')) {
                responseData = await response.json();
            } else if (contentType && contentType.includes('text/')) {
                responseData = await response.text();
            } else {
                responseData = await response.blob();
            }

            if (!response.ok) {
                throw new Error(responseData.error?.message || responseData.detail || `HTTP ${response.status}`);
            }

            return responseData;
        } catch (error) {
            console.error(`API Error (${method} ${endpoint}):`, error);
            throw error;
        }
    }

    // GET request
    async get(endpoint, params = {}) {
        const searchParams = new URLSearchParams(params);
        const queryString = searchParams.toString();
        const url = queryString ? `${endpoint}?${queryString}` : endpoint;
        return this.request('GET', url);
    }

    // POST request
    async post(endpoint, data) {
        const isFormData = data instanceof FormData;
        return this.request('POST', endpoint, data, isFormData);
    }

    // PUT request
    async put(endpoint, data) {
        const isFormData = data instanceof FormData;
        return this.request('PUT', endpoint, data, isFormData);
    }

    // DELETE request
    async delete(endpoint) {
        return this.request('DELETE', endpoint);
    }

    // Interview endpoints
    async prepareInterview(jobDescription, resume) {
        return this.post('/interview/prepare', {
            job_description: jobDescription,
            resume: resume
        });
    }

    async prepareInterviewFiles(jdFile, resumeFile) {
        const formData = new FormData();
        formData.append('jd_file', jdFile);
        formData.append('resume_file', resumeFile);
        return this.post('/interview/prepare-files', formData);
    }

    async startInterview(sessionId, interviewMode = 'challenging', multiVoice = false) {
        return this.post(`/interview/${sessionId}/start`, {
            interview_mode: interviewMode,
            multi_voice: multiVoice
        });
    }

    async recordAnswer(sessionId, questionNumber, audioFile) {
        const formData = new FormData();
        formData.append('question_number', questionNumber);
        
        // Determine file extension from mime type
        const mimeType = audioFile.type;
        let extension = '.webm'; // default
        
        if (mimeType.includes('mp4')) {
            extension = '.mp4';
        } else if (mimeType.includes('mpeg')) {
            extension = '.mp3';
        } else if (mimeType.includes('wav')) {
            extension = '.wav';
        } else if (mimeType.includes('webm')) {
            extension = '.webm';
        }
        
        const filename = `answer_${questionNumber}${extension}`;
        formData.append('audio_file', audioFile, filename);
        
        return this.post(`/interview/${sessionId}/record-answer`, formData);
    }

    async getInterviewResults(sessionId) {
        return this.get(`/interview/${sessionId}/results`);
    }

    async getActiveSessions() {
        return this.get('/interview/sessions/active');
    }

    async deleteSession(sessionId) {
        return this.delete(`/interview/${sessionId}`);
    }

    async downloadTranscript(sessionId) {
        return this.get(`/interview/${sessionId}/transcript/download`);
    }

    async getCandidateInfo(sessionId) {
        return this.get(`/interview/${sessionId}/candidate-info`);
    }

    // Question endpoints
    async generateQuestions(jobDescription, resume, numQuestions = 5) {
        return this.post('/questions/generate', {
            job_description: jobDescription,
            resume: resume,
            num_questions: numQuestions
        });
    }

    async generateFollowUpQuestion(originalQuestion, candidateResponse, jobDescription, resume) {
        return this.post('/questions/follow-up', {
            original_question: originalQuestion,
            candidate_response: candidateResponse,
            job_description: jobDescription,
            resume: resume
        });
    }

    async addQuestionsToBank(jobTitle, questions, category = null) {
        return this.post('/questions/bank/add', {
            job_title: jobTitle,
            questions: questions,
            category: category
        });
    }

    async searchQuestionBank(jobTitle, limit = 10) {
        return this.post('/questions/bank/search', {
            job_title: jobTitle,
            limit: limit
        });
    }

    async validateQuestion(text) {
        return this.post('/questions/validate', { text });
    }

    async getQuestionBankStats() {
        return this.get('/questions/bank/stats');
    }

    // Grading endpoints
    async gradeResponse(question, candidateResponse, jobDescription, resume) {
        return this.post('/grading/grade', {
            question: question,
            candidate_response: candidateResponse,
            job_description: jobDescription,
            resume: resume
        });
    }

    async gradeBatchResponses(responses, jobDescription, resume) {
        return this.post('/grading/grade-batch', {
            responses: responses,
            job_description: jobDescription,
            resume: resume
        });
    }

    async getGradingCriteria() {
        return this.get('/grading/criteria');
    }

    async generatePerformanceComment(questionResponsePairs, grades, jobDescription, resume) {
        return this.post('/grading/performance-comment', {
            question_response_pairs: questionResponsePairs,
            grades: grades,
            job_description: jobDescription,
            resume: resume
        });
    }

    async compareResponses(responses) {
        return this.post('/grading/compare-responses', responses);
    }

    // System endpoints
    async getSystemHealth() {
        return this.get('/system/health');
    }

    async getSystemConfig() {
        return this.get('/system/config');
    }

    async getAudioDevices() {
        return this.get('/system/audio/devices');
    }

    async testAudio() {
        return this.post('/system/audio/test');
    }

    async getLLMProviders() {
        return this.get('/system/llm/providers');
    }

    async getSystemInfo() {
        return this.get('/system/info');
    }

    async getMemoryUsage() {
        return this.get('/system/memory');
    }

    async cleanupSessions(cleanupAll = false, sessionIds = []) {
        return this.post('/system/sessions/cleanup', {
            cleanup_all: cleanupAll,
            session_ids: sessionIds
        });
    }

    async restartServices(service = 'all') {
        return this.post('/system/restart-services', null, { service });
    }

    async getRecentLogs(lines = 100, level = 'INFO') {
        return this.get('/system/logs/recent', { lines, level });
    }

    async speakText(text, emotion = 'neutral') {
        return this.post('/system/tts/speak', { text, emotion });
    }

    // Database endpoints
    async getDatabaseStats() {
        return this.get('/database/stats');
    }

    async findSimilarResponses(response, minGrade = 0, limit = 5) {
        return this.post('/database/similar-responses', {
            response: response,
            min_grade: minGrade,
            limit: limit
        });
    }

    async findSimilarCandidates(combinedResponses, limit = 5) {
        return this.post('/database/similar-candidates', {
            combined_responses: combinedResponses,
            limit: limit
        });
    }

    async storeResponse(question, response, grade, candidateId) {
        return this.post('/database/store-response', {
            question: question,
            response: response,
            grade: grade,
            candidate_id: candidateId
        });
    }

    async storeQuestions(jobTitle, questions) {
        return this.post('/database/store-questions', {
            job_title: jobTitle,
            questions: questions
        });
    }

    async getDatabaseHealth() {
        return this.get('/database/health');
    }

    async cleanupOldData(daysOld = 30) {
        return this.delete('/database/cleanup-old-data', { days_old: daysOld });
    }

    async exportData(collection = 'all', format = 'json') {
        return this.get('/database/export', { collection, format });
    }

    async getAllSessions(limit = 50, offset = 0, status = null) {
        const params = { limit, offset };
        if (status) params.status = status;
        return this.get('/database/sessions', params);
    }

    // Verification endpoints
    async verifyLiveness(timeout = 10, cameraIndex = 0, headless = false) {
        return this.post('/verification/verify-liveness', null, { 
            timeout, 
            camera_index: cameraIndex, 
            headless 
        });
    }

    // Authentication endpoints
    async signup(fullName, email, password) {
        return this.post('/auth/signup', {
            full_name: fullName,
            email: email,
            password: password
        });
    }

    async login(email, password) {
        return this.post('/auth/login', {
            email: email,
            password: password
        });
    }

    async checkEmailAvailability(email) {
        return this.post('/auth/check-email', {
            email: email
        });
    }

    async getAuthHealth() {
        return this.get('/auth/health');
    }

    // Utility methods
    formatError(error) {
        if (error.response && error.response.data) {
            return error.response.data.error?.message || error.response.data.detail || error.message;
        }
        return error.message || 'An unknown error occurred';
    }

    // File download helper
    async downloadFile(url, filename) {
        try {
            const response = await fetch(url);
            const blob = await response.blob();
            
            const link = document.createElement('a');
            link.href = URL.createObjectURL(blob);
            link.download = filename;
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            URL.revokeObjectURL(link.href);
        } catch (error) {
            console.error('Download error:', error);
            throw error;
        }
    }
}

// Create global API client instance
const api = new APIClient();

// Export for module use
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { APIClient, api };
}