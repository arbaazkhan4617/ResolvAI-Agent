document.getElementById('scan-logs-btn').addEventListener('click', async () => {
    const btn = document.getElementById('scan-logs-btn');
    const actionText = document.getElementById('btn-action');

    // Prevent multiple connections
    if (btn.classList.contains('active')) return;

    // UI Toggle
    btn.classList.add('active');
    actionText.textContent = 'LISTENING';
    actionText.style.color = '#00FFCC';

    document.getElementById('result-card').classList.add('hidden');

    const terminal = document.getElementById('terminal-logs');
    terminal.innerHTML = '<div class="cursor"></div>';

    const appendLog = (msg, type = 'system') => {
        const cursor = terminal.querySelector('.cursor');
        if (cursor) terminal.removeChild(cursor);

        const line = document.createElement('div');
        line.className = `log-line ${type}`;
        line.textContent = msg;

        terminal.appendChild(line);
        if (cursor) terminal.appendChild(cursor);
        terminal.scrollTop = terminal.scrollHeight;
    };

    appendLog('📡 OPENING LIVE TELEMETRY CONNECTION...', 'system');

    // Prepare payload
    const payload = {
        repo_url: document.getElementById('repo_url').value,
        log_file_path: document.getElementById('log_file_path').value
    };

    try {
        const response = await fetch('/api/watch-logs', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (!response.ok) {
            throw new Error(`HTTP status: ${response.status} ${response.statusText}. Did you restart the server?`);
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder("utf-8");
        let buffer = '';

        while (true) {
            const { done, value } = await reader.read();
            if (done) {
                appendLog('[*] Connection lost to Autopilot.', 'action');
                btn.classList.remove('active');
                actionText.textContent = 'ENGAGE';
                break;
            }

            buffer += decoder.decode(value, { stream: true });

            // SSE chunks end with double newline
            const chunks = buffer.split('\n\n');
            buffer = chunks.pop(); // keep the incomplete part in the buffer

            for (const chunk of chunks) {
                if (chunk.startsWith('data: ')) {
                    const dataStr = chunk.substring(6);
                    try {
                        const data = JSON.parse(dataStr);
                        if (data.type === 'log') {
                            let type = 'system';
                            if (data.message.includes('[+]') || data.message.includes('[SUCCESS]') || data.message.includes('ENGAGED') || data.message.includes('RESUMED')) type = 'success';
                            if (data.message.includes('[-]')) type = 'action';
                            if (data.message.includes('[🚨]')) type = 'action';
                            appendLog(data.message, type);
                        } else if (data.type === 'result') {
                            if (data.data.status === 'success') {
                                appendLog(`[✓] Pull Request Created and Auto-Merged!`, 'success');
                                document.getElementById('result-card').classList.remove('hidden');
                                document.getElementById('pr-link').href = data.data.pr_url;
                            } else {
                                appendLog(`[❌] Agent encountered an error: ${JSON.stringify(data.data)}`, 'action');
                            }
                        } else if (data.type === 'error') {
                            appendLog(`[❌] Fatal Agent Error: ${data.message}`, 'action');
                            btn.classList.remove('active');
                            actionText.textContent = 'ENGAGE';
                        }
                    } catch (e) {
                        console.error("Error parsing JSON chunk:", dataStr);
                    }
                }
            }
        }
    } catch (error) {
        appendLog(`[❌] Network error: ${error.message}`, 'action');
        btn.classList.remove('active');
        actionText.textContent = 'ENGAGE';
    }
});
