#!/usr/bin/env node
// MCP stdio client for the sabereen Eitaa bridge (pure Node stdlib, no deps).
// Speaks JSON-RPC 2.0 over stdio: initialize -> tools/list | tools/call.
// Refuses to run unless EITAA_MCP_APPROVED=1 is set in its environment:
// the upstream sabereen/eitaa-mcp package failed a runtime execution-risk
// check, and the user explicitly approved installing/running it on
// 2026-12-05 ("yes, install and test it despite the warning").
// It passes only non-secret configuration to the child process. It never
// passes a token, password, cookie or OTP. The bridge loads its own .env
// (EITAA_PHONE, EITAA_WRITE_MODE, EITAA_MEDIA_ROOT, ...) from the project
// directory; nothing secret is set here.
import { spawn } from 'node:child_process';
import fs from 'node:fs';

const APPROVED = process.env.EITAA_MCP_APPROVED === '1';
if (!APPROVED) {
  console.error('Refusing to run: the Eitaa MCP server has not been approved for execution yet (set EITAA_MCP_APPROVED=1).');
  process.exit(2);
}

function parseArgs(argv) {
  const out = { positional: [], flags: {} };
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg.startsWith('--')) {
      const key = arg.slice(2);
      if (key === 'server-args') {
        (out.flags['server-args'] ??= []).push(argv[++i]);
      } else {
        out.flags[key] = argv[++i];
      }
    } else {
      out.positional.push(arg);
    }
  }
  return out;
}

// Only non-secret EITAA_* overrides are forwarded; the bridge reads its
// .env itself. Never forward anything that could hold a token or code.
function childEnv() {
  const env = {
    PATH: process.env.PATH || '/usr/bin:/bin',
    HOME: process.env.HOME || '',
    LANG: process.env.LANG || 'C.UTF-8',
    TMPDIR: process.env.TMPDIR || '/tmp',
  };
  for (const [k, v] of Object.entries(process.env)) {
    if (k.startsWith('EITAA_') && !/SECRET|TOKEN|PASSWORD|CODE/i.test(k)) env[k] = v;
  }
  return env;
}

class StdioRpc {
  constructor(command, args) {
    this.proc = spawn(command, args, { stdio: ['pipe', 'pipe', 'pipe'], env: childEnv() });
    this.buf = '';
    this.nextId = 1;
    this.pending = new Map();
    this.stderr = '';
    this.proc.stderr.on('data', (d) => { this.stderr += d.toString('utf-8'); });
    this.proc.stdout.on('data', (d) => {
      this.buf += d.toString('utf-8');
      let idx;
      while ((idx = this.buf.indexOf('\n')) >= 0) {
        const line = this.buf.slice(0, idx).trim();
        this.buf = this.buf.slice(idx + 1);
        if (!line) continue;
        let msg;
        try { msg = JSON.parse(line); } catch { continue; }
        if (msg.id !== undefined && this.pending.has(msg.id)) {
          const { resolve, reject } = this.pending.get(msg.id);
          this.pending.delete(msg.id);
          if (msg.error) reject(new Error(`JSON-RPC ${msg.error.code}: ${msg.error.message}`));
          else resolve(msg.result);
        }
      }
    });
    this.proc.on('exit', (code) => {
      for (const { reject } of this.pending.values()) reject(new Error(`MCP server exited (code ${code})`));
      this.pending.clear();
    });
  }

  request(method, params, timeoutMs) {
    const id = this.nextId++;
    const payload = JSON.stringify({ jsonrpc: '2.0', id, method, params }) + '\n';
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pending.delete(id);
        reject(new Error(`CALL_TIMED_OUT after ${timeoutMs}ms`));
      }, timeoutMs);
      this.pending.set(id, {
        resolve: (v) => { clearTimeout(timer); resolve(v); },
        reject: (e) => { clearTimeout(timer); reject(e); },
      });
      this.proc.stdin.write(payload, (err) => { if (err) reject(err); });
    });
  }

  notify(method, params) {
    this.proc.stdin.write(JSON.stringify({ jsonrpc: '2.0', method, params }) + '\n');
  }

  async initialize(timeoutMs) {
    const result = await this.request('initialize', {
      protocolVersion: '2025-03-26',
      capabilities: {},
      clientInfo: { name: 'muse-eitaa-client', version: '0.1.0' },
    }, timeoutMs);
    this.notify('notifications/initialized', {});
    return result;
  }

  close() {
    try { this.proc.stdin.end(); } catch { /* already closed */ }
    setTimeout(() => { try { this.proc.kill(); } catch { /* already dead */ } }, 2000).unref?.();
  }
}

async function main() {
  const { positional, flags } = parseArgs(process.argv.slice(2));
  const command = positional[0];
  const serverCommand = flags['server-command'];
  const serverArgs = flags['server-args'] || [];
  if (!serverCommand || serverArgs.length === 0) {
    console.error('Pass --server-command and at least one --server-args for the MCP server to run.');
    process.exit(2);
  }
  const timeoutMs = Number(flags['timeout-ms'] || 150000);
  const rpc = new StdioRpc(serverCommand, serverArgs);
  try {
    await rpc.initialize(timeoutMs);
    if (command === 'list-tools') {
      const result = await rpc.request('tools/list', flags.cursor ? { cursor: flags.cursor } : {}, timeoutMs);
      console.log(JSON.stringify(result, null, 2));
      return;
    }
    if (command === 'call-tool') {
      const name = flags.name;
      if (!name) {
        console.error('call-tool needs --name.');
        process.exit(2);
      }
      const argsFile = flags['arguments-file'];
      const args = argsFile ? JSON.parse(fs.readFileSync(argsFile, 'utf-8')) : {};
      const result = await rpc.request('tools/call', { name, arguments: args }, timeoutMs);
      console.log(JSON.stringify(result, null, 2));
      if (result.isError) process.exitCode = 1;
      return;
    }
    console.error('Usage: mcp_client.mjs list-tools | call-tool --name <tool> --arguments-file <path>');
    process.exit(2);
  } catch (error) {
    console.error('MCP client failed: ' + (error?.message || error));
    if (rpc.stderr) console.error('Server stderr (truncated):\n' + rpc.stderr.slice(-2000));
    process.exit(1);
  } finally {
    rpc.close();
  }
}

main();
