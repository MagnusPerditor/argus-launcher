const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('argusIntro', { done: () => ipcRenderer.send('intro:done') });
