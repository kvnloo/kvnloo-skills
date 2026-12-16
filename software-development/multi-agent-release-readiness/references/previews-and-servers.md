# Previews and Servers

- Never point a reviewer at a worktree agents are still editing. Hot reload will change the page under them. Serve from a frozen revision and show its SHA and dirty fingerprint.
- Exercise the exact action you want reviewed before sharing the link.
- A fixed port can already be held by a healthy server from the wrong worktree. Before trusting it, resolve the listener PID, command and working directory, and compare the served entry-asset hash with the candidate build. Stop a listener only after identifying its owner.
- If a functional run passes from a dirty tree but the clean-revision gate fails, report functional evidence and keep the gate red.
