import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { Send, Upload, BookOpen, Bot, User, Loader2 } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import './App.css';

const App = () => {
    const [messages, setMessages] = useState([
        { text: "Hello! I'm your B.Tech study assistant. Upload your documents or ask me any academic questions to get started.", sender: 'bot' }
    ]);
    const [input, setInput] = useState('');
    const [subjectName, setSubjectName] = useState('');
    const [subjectDescription, setSubjectDescription] = useState('');
    const [uploadStatus, setUploadStatus] = useState('');
    const [isTyping, setIsTyping] = useState(false);
    const chatEndRef = useRef(null);

    const scrollToBottom = () => {
        chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages]);

    const handleFileUpload = async (e) => {
        const file = e.target.files[0];
        if (!file) return;

        setUploadStatus('Uploading...');
        const formData = new FormData();
        formData.append('file', file);

        try {
            const response = await axios.post('http://localhost:8000/upload', formData);
            setUploadStatus(response.data.message);
        } catch (error) {
            setUploadStatus('Upload failed.');
        }
    };

    const handleSendMessage = async () => {
        if (!input.trim()) return;

        const userQuery = input;
        setMessages(prev => [...prev, { text: userQuery, sender: 'user' }]);
        setInput('');
        setIsTyping(true);

        try {
            const formData = new FormData();
            formData.append('query', userQuery);
            formData.append('subject_name', subjectName);
            formData.append('subject_description', subjectDescription);

            const response = await axios.post('http://localhost:8000/chat', formData);
            setMessages(prev => [...prev, { text: response.data.response, sender: 'bot' }]);
        } catch (error) {
            setMessages(prev => [...prev, { text: "Error reaching server. Is it running?", sender: 'bot' }]);
        } finally {
            setIsTyping(false);
        }
    };

    return (
        <div className="app-container">
            <aside className="sidebar">
                <div className="logo">
                    <BookOpen className="icon-purple" />
                    <h1>Academix</h1>
                </div>

                <div className="context-section">
                    <h3>Subject Context</h3>
                    <div className="input-group">
                        <input
                            type="text"
                            placeholder="Subject Name (e.g. Operating Systems)"
                            value={subjectName}
                            onChange={(e) => setSubjectName(e.target.value)}
                            className="context-input"
                        />
                        <textarea
                            placeholder="Brief description or topics..."
                            value={subjectDescription}
                            onChange={(e) => setSubjectDescription(e.target.value)}
                            className="context-textarea"
                        />
                    </div>
                </div>

                <div className="upload-section">
                    <h3>Study Material</h3>
                    <label className="upload-card">
                        <Upload size={24} />
                        <span>Choose PDF</span>
                        <input type="file" onChange={handleFileUpload} hidden accept=".pdf" />
                    </label>
                    {uploadStatus && <div className="status-badge">{uploadStatus}</div>}
                </div>
            </aside>

            <main className="chat-interface">
                <header className="chat-header">
                    <div>
                        <h2>B.Tech Study Companion</h2>
                        <p>Smart RAG & Web-enabled Assistant</p>
                    </div>
                    <div className="api-badge">Groq / Llama 3</div>
                </header>

                <div className="chat-box">
                    {messages.map((msg, i) => (
                        <div key={i} className={`message-wrapper ${msg.sender}`}>
                            <div className="avatar">
                                {msg.sender === 'bot' ? <Bot size={18} /> : <User size={18} />}
                            </div>
                            <div className="message-content">
                                {msg.sender === 'bot' ? (
                                    <ReactMarkdown>{msg.text}</ReactMarkdown>
                                ) : (
                                    msg.text
                                )}
                            </div>
                        </div>
                    ))}
                    {isTyping && (
                        <div className="message-wrapper bot">
                            <div className="avatar"><Bot size={18} /></div>
                            <div className="message-content typing">
                                <Loader2 className="animate-spin" /> Studying...
                            </div>
                        </div>
                    )}
                    <div ref={chatEndRef} />
                </div>

                <div className="input-area">
                    <div className="input-wrapper">
                        <input
                            type="text"
                            value={input}
                            onChange={(e) => setInput(e.target.value)}
                            onKeyPress={(e) => e.key === 'Enter' && handleSendMessage()}
                            placeholder="Ask about subjects, syllabus, or documents..."
                        />
                        <button onClick={handleSendMessage} className="send-btn">
                            <Send size={20} />
                        </button>
                    </div>
                </div>
            </main>
        </div>
    );
};

export default App;
