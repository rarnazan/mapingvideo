/* Optional design-time step. The renderer only needs the generated lookup table. */
const {spring, Easing, interpolate} = require('remotion');
const fs=require('node:fs');
const theme={entry:{damping:17,stiffness:555,mass:.48},exit:Easing.bezier(.45,0,.8,.4)};
const at=(frame,fps)=>{
  const p=spring({frame,fps,config:theme.entry});
  return [Math.round(90+10*p),Math.round(7*(1-p)),Math.max(0,Math.round(38*(1-p)))];
};
const fps=30;
const ins=Array.from({length:Math.ceil(fps*.17)},(_,i)=>at(i,fps));
const outs=[0,1,2].map(x=>interpolate(x,[0,2],[0,1],{easing:theme.exit,extrapolateLeft:'clamp',extrapolateRight:'clamp'}));
fs.writeFileSync(__dirname+'/pulse.json',JSON.stringify({fps,ins,outs}));console.log({fps,ins,outs});
