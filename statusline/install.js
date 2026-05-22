#!/usr/bin/env node
// One-click installer for Claude Code context-statusline
// Usage: node install.js
const fs = require('fs');
const path = require('path');
const os = require('os');

const SCRIPT_NAME = 'context-statusline.js';
const SOURCE = path.join(__dirname, SCRIPT_NAME);

const isWindows = os.platform() === 'win32';
const claudeDir = path.join(os.homedir(), '.claude');
const scriptsDir = path.join(claudeDir, 'scripts');
const settingsFile = path.join(claudeDir, 'settings.json');

// Ensure scripts directory exists
if (!fs.existsSync(scriptsDir)) {
  fs.mkdirSync(scriptsDir, { recursive: true });
  console.log('Created directory:', scriptsDir);
}

// Copy script
const dest = path.join(scriptsDir, SCRIPT_NAME);
fs.copyFileSync(SOURCE, dest);
console.log('Copied:', dest);

// Backup settings.json before modifying
if (fs.existsSync(settingsFile)) {
  const backup = settingsFile + '.bak';
  fs.copyFileSync(settingsFile, backup);
  console.log('Backup:', backup);
}

// Update settings.json
let settings = {};
if (fs.existsSync(settingsFile)) {
  try {
    settings = JSON.parse(fs.readFileSync(settingsFile, 'utf8'));
  } catch (e) {
    console.error('Error: Failed to parse existing settings.json:', e.message);
    console.error('Restore from backup:', settingsFile + '.bak');
    process.exit(1);
  }
}

const scriptPath = isWindows
  ? dest.replace(/\\/g, '/')
  : dest;

if (settings.statusLine) {
  console.log('Overwriting existing statusLine config:');
  console.log('  Old:', JSON.stringify(settings.statusLine));
}

settings.statusLine = {
  type: 'command',
  command: `node "${scriptPath}"`
};

try {
  fs.writeFileSync(settingsFile, JSON.stringify(settings, null, 2));
  console.log('Updated settings.json with statusLine command');
} catch (e) {
  console.error('Error: Failed to write settings.json:', e.message);
  console.error('Restore from backup:', settingsFile + '.bak');
  process.exit(1);
}

console.log('\nDone! Restart Claude Code to see the new statusline.');
