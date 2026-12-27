// OCF Android host: one app-owned absolute clock, no localStorage, no WebView
// documents or audio. The kit's true live WebGL landscape remains interactive.
window.OCFPathsHost=Object.freeze({
  init(raw,slot,seconds){window.OCFPaths.setMap(raw);window.OCFPaths.sync(slot,seconds,false);
    window.OCFPaths.controls(false);document.body.classList.remove('host-pending');return window.OCFPaths.startHost();},
  ready(){const r=canvas.getBoundingClientRect();return Boolean(window.OCFPaths&&window.OCFPaths.state().painted&&!window.OCFPaths.state().lost&&!gl.isContextLost()&&r.width>1&&r.height>1&&canvas.width>1&&canvas.height>1);},
  setMap(raw){window.OCFPaths.setMap(raw);window.OCFPaths.controls(false);return true;},
  sync(slot,seconds,playing){window.OCFPaths.sync(slot,seconds,playing);return true;},
  pause(){window.OCFPaths.pause();return true;},
  resetCamera(){$('center').click();return true;},
  state(){return {...window.OCFPaths.state(),ready:this.ready()};}
});
window.OCFPaths.pause();
window.OCFPaths.controls(false);
