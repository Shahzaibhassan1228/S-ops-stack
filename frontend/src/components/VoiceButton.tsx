import React from "react";

interface Props {
  isRecording: boolean;
  onToggle: () => void;
  disabled: boolean;
}

const VoiceButton: React.FC<Props> = ({ isRecording, onToggle, disabled }) => {
  return (
    <button
      className={`voice-btn ${isRecording ? "recording" : ""}`}
      onClick={onToggle}
      disabled={disabled}
      title={isRecording ? "Stop recording" : "Start recording"}
    >
      <svg viewBox="0 0 24 24" width="22" height="22" fill="currentColor">
        {isRecording ? (
          <rect x="6" y="6" width="12" height="12" rx="2" />
        ) : (
          <>
            <path d="M12 1a4 4 0 0 0-4 4v6a4 4 0 0 0 8 0V5a4 4 0 0 0-4-4z" />
            <path d="M19 11a7 7 0 0 1-14 0H3a9 9 0 0 0 8 8.94V23h2v-3.06A9 9 0 0 0 21 11h-2z" />
          </>
        )}
      </svg>
      <span>{isRecording ? "Stop" : "Voice"}</span>
    </button>
  );
};

export default VoiceButton;
