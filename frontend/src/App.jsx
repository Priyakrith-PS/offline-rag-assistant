import { useState, useEffect, useRef } from "react";
import axios from "axios";
import "./App.css";

function App() {
  const [messages, setMessages] = useState([
    { sender: "ai", text: "Hello! Upload a manual or ask me a question." },
  ]);
  const [input, setInput] = useState("");
  const [threadId, setThreadId] = useState("");
  const [isUploading, setIsUploading] = useState(false);
  const [isThinking, setIsThinking] = useState(false);

  const chatEndRef = useRef(null);

  // Initialize unique Thread ID for memory
  useEffect(() => {
    let storedId = localStorage.getItem("thread_id");
    if (!storedId) {
      storedId = crypto.randomUUID();
      localStorage.setItem("thread_id", storedId);
    }
    setThreadId(storedId);
  }, []);

  // Auto-scroll to latest message
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isThinking]);

  const handleSendMessage = async () => {
    if (!input.trim()) return;

    // 1. Add User Message
    const newMsg = { sender: "user", text: input };
    setMessages((prev) => [...prev, newMsg]);
    setInput("");
    setIsThinking(true); // Start animation

    try {
      // 2. Send to Backend
      const response = await axios.post("http://localhost:8000/chat", {
        message: input,
        thread_id: threadId,
      });

      // 3. Add AI Response
      setMessages((prev) => [
        ...prev,
        { sender: "ai", text: response.data.response },
      ]);
    } catch (error) {
      console.error("Error chatting:", error);
      setMessages((prev) => [
        ...prev,
        { sender: "ai", text: "Error connecting to backend." },
      ]);
    } finally {
      setIsThinking(false); // Stop animation
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    setIsUploading(true);
    const formData = new FormData();
    formData.append("file", file);

    try {
      await axios.post("http://localhost:8000/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      alert("Success! Manual indexed.");
    } catch (error) {
      alert("Upload failed.");
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <div className="container">
      <h1 className="header">📚 AI Manual Assistant</h1>

      {/* Upload Section */}
      <div className="upload-box">
        <h3>Update Documentation</h3>
        <input
          type="file"
          accept=".pdf"
          onChange={handleFileUpload}
          disabled={isUploading}
        />
        {isUploading && <p>Processing PDF... this may take a moment.</p>}
      </div>

      {/* Chat Interface */}
      <div className="chat-window">
        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`message ${
              msg.sender === "user" ? "user-msg" : "ai-msg"
            }`}
          >
            {msg.text}
          </div>
        ))}

        {/* Thinking Indicator */}
        {isThinking && (
          <div className="typing-indicator">
            <div className="dot"></div>
            <div className="dot"></div>
            <div className="dot"></div>
          </div>
        )}

        <div ref={chatEndRef} />
      </div>

      {/* Input Area */}
      <div className="input-area">
        <input
          className="input-field"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyPress={(e) => e.key === "Enter" && handleSendMessage()}
          placeholder="Ask a question..."
          disabled={isThinking}
        />
        <button
          className="send-btn"
          onClick={handleSendMessage}
          disabled={isThinking || !input.trim()}
        >
          {isThinking ? "..." : "Send"}
        </button>
      </div>
    </div>
  );
}

export default App;
