import React, { useEffect, useRef } from "react";

interface Props {
  logs: string[];
}

const LogsPanel: React.FC<Props> = ({ logs }) => {
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [logs]);

  return (
    <div className="logs-panel">
      <h3 className="panel-title">Agent Logs</h3>
      <div className="logs-content">
        {logs.length === 0 && <p className="empty-logs">No logs yet…</p>}
        {logs.map((log, i) => (
          <pre key={i} className="log-entry">
            {log}
          </pre>
        ))}
        <div ref={endRef} />
      </div>
    </div>
  );
};

export default LogsPanel;
