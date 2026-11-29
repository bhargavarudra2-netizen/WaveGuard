// ============================================================
// ClaudeAssistantView.tsx — AI CSI Expert Assistant View
// ============================================================

import { useState } from 'react';
import './Views.css';

interface QAPair {
  question: string;
  answer: string;
}

const PRESET_TOPICS: QAPair[] = [
  {
    question: "What is Wi-Fi CSI (Channel State Information)?",
    answer: "Channel State Information (CSI) captures how Wi-Fi signals propagate from a transmitter (TX) to a receiver (RX) across individual subcarriers. Unlike RSSI (which gives a single aggregated power number), CSI provides per-subcarrier complex numbers representing amplitude attenuation and phase shift caused by reflections from surrounding walls and human bodies."
  },
  {
    question: "How does WAVEGUARD detect human presence without cameras?",
    answer: "The human body is composed of approximately 60% water, creating strong RF reflection and absorption boundaries for 2.4 GHz signals. When a person enters a room, multipath reflections change drastically, causing noticeable variance and correlation shifts across OFDM subcarriers even if the person is stationary (due to chest movement from breathing)."
  },
  {
    question: "Why separate OCCUPIED_STATIONARY from OCCUPIED_MOVING?",
    answer: "A key scientific principle in Wi-Fi sensing is that movement does not prove presence, and stationary presence does not cause gross movement. Mechanical objects (fans, curtains, HVAC) cause movement without human presence. By decomposing signals into respiratory micro-Doppler (~0.2-0.35 Hz) versus wideband macro-movement, WAVEGUARD ensures accurate, robust occupancy detection."
  },
  {
    question: "How will the ESP32-S3 hardware connect to this dashboard?",
    answer: "The ESP32-S3 runs the `firmware/csi_recv` firmware, capturing 802.11n packets in promiscuous mode. It streams 25-column CSV lines over UART at 921600 baud. The Python backend (`backend_service.py`) reads this serial stream, applies our feature extraction and Random Forest classifier, and feeds live JSON payloads to this dashboard over REST/WebSockets."
  }
];

export default function ClaudeAssistantView() {
  const [selectedTopic, setSelectedTopic] = useState<QAPair>(PRESET_TOPICS[0]);

  return (
    <div className="view-page">
      <div className="view-header">
        <div>
          <span className="view-tag">AI RF DIAGNOSTICS &amp; THEORY</span>
          <h2 className="view-title">Claude Sensing Assistant</h2>
        </div>
        <div className="view-pill">Project Knowledgebase &amp; Architecture</div>
      </div>

      <div className="assistant-container">
        <div className="assistant-sidebar-topics">
          <span className="topics-heading">Select an Investigation Topic:</span>
          {PRESET_TOPICS.map((topic, i) => (
            <button
              key={i}
              type="button"
              className={`topic-btn ${selectedTopic.question === topic.question ? 'topic-btn--active' : ''}`}
              onClick={() => setSelectedTopic(topic)}
            >
              {topic.question}
            </button>
          ))}
        </div>

        <div className="assistant-chat-panel">
          <div className="chat-msg chat-msg--user">
            <span className="msg-avatar">USER</span>
            <div className="msg-content">{selectedTopic.question}</div>
          </div>
          <div className="chat-msg chat-msg--assistant">
            <span className="msg-avatar msg-avatar--ai">CLAUDE</span>
            <div className="msg-content">{selectedTopic.answer}</div>
          </div>
        </div>
      </div>
    </div>
  );
}
