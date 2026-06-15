import { useState } from "react";
import axios from "axios";

function AIChat() {

    const [open, setOpen] = useState(false);
    const [message, setMessage] = useState("");
    const [messages, setMessages] = useState([]);

    const sendMessage = async () => {

        if (!message.trim()) return;

        const userMessage = {
            role: "user",
            content: message
        };

        setMessages(prev => [...prev, userMessage]);

        try {

            const response = await axios.post(
    "http://localhost:8080/api/ai/chat",
                {
                    message: message
                }
            );

           const aiMessage = {
    role: "assistant",
    content: response.data.answer
};

            setMessages(prev => [...prev, aiMessage]);

        } catch (error) {

            setMessages(prev => [
                ...prev,
                {
                    role: "assistant",
                    content: "Không kết nối được AI"
                }
            ]);

        }

        setMessage("");
    };

    return (
        <>
            {/* Bong bóng chat */}

            <div
                onClick={() => setOpen(!open)}
                style={{
                    position: "fixed",
                    right: "20px",
                    bottom: "20px",
                    width: "60px",
                    height: "60px",
                    borderRadius: "50%",
                    background: "#1976d2",
                    color: "white",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    cursor: "pointer",
                    fontSize: "28px",
                    zIndex: 9999
                }}
            >
                💬
            </div>

            {open && (
                <div
                    style={{
                        position: "fixed",
                        right: "20px",
                        bottom: "90px",
                        width: "350px",
                        height: "500px",
                        background: "#fff",
                        border: "1px solid #ddd",
                        borderRadius: "10px",
                        display: "flex",
                        flexDirection: "column",
                        zIndex: 9999
                    }}
                >

                    <div
                        style={{
                            padding: "12px",
                            background: "#1976d2",
                            color: "white"
                        }}
                    >
                        AI Car Consultant
                    </div>

                    <div
                        style={{
                            flex: 1,
                            overflowY: "auto",
                            padding: "10px"
                        }}
                    >
                        {messages.map((msg, index) => (
                            <div
                                key={index}
                                style={{
                                    marginBottom: "10px"
                                }}
                            >
                                <b>
                                    {msg.role === "user"
                                        ? "Bạn"
                                        : "AI"}
                                    :
                                </b>{" "}
                                {msg.content}
                            </div>
                        ))}
                    </div>

                    <div
                        style={{
                            display: "flex",
                            borderTop: "1px solid #ddd"
                        }}
                    >
                        <input
                            style={{
                                flex: 1,
                                padding: "10px"
                            }}
                            value={message}
                            onChange={(e) =>
                                setMessage(e.target.value)
                            }
                            onKeyDown={(e) => {
                                if (e.key === "Enter") {
                                    sendMessage();
                                }
                            }}
                        />

                        <button
                            onClick={sendMessage}
                        >
                            Gửi
                        </button>
                    </div>

                </div>
            )}
        </>
    );
}

export default AIChat;