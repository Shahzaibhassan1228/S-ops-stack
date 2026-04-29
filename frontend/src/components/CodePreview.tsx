import React, { useState } from "react";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { vscDarkPlus } from "react-syntax-highlighter/dist/esm/styles/prism";

interface Props {
  code: string;
  files: string[];
}

const CodePreview: React.FC<Props> = ({ code, files }) => {
  const [collapsed, setCollapsed] = useState(false);

  if (!code && files.length === 0) {
    return (
      <div className="code-preview">
        <h3 className="panel-title">Code Preview</h3>
        <p className="empty-code">Generated code will appear here…</p>
      </div>
    );
  }

  return (
    <div className="code-preview">
      <div className="panel-header">
        <h3 className="panel-title">Code Preview</h3>
        <button className="collapse-btn" onClick={() => setCollapsed(!collapsed)}>
          {collapsed ? "▶ Expand" : "▼ Collapse"}
        </button>
      </div>

      {files.length > 0 && (
        <div className="file-list">
          <strong>Generated files:</strong>
          <ul>
            {files.map((f, i) => (
              <li key={i}>{f}</li>
            ))}
          </ul>
        </div>
      )}

      {!collapsed && code && (
        <SyntaxHighlighter
          language="python"
          style={vscDarkPlus}
          showLineNumbers
          wrapLines
          customStyle={{ margin: 0, borderRadius: "0 0 8px 8px", fontSize: "13px" }}
        >
          {code}
        </SyntaxHighlighter>
      )}
    </div>
  );
};

export default CodePreview;
