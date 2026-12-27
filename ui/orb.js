// Procedural light filaments. Draw once per resize, with no background render loop.
function paintSky() {
  const c = document.getElementById('sky');
  const w = c.offsetWidth, h = c.offsetHeight;
  if (!w) return;
  const scale = Math.min(window.devicePixelRatio || 1, 2);
  c.width = w * scale; c.height = h * scale;
  const g = c.getContext('2d');
  g.scale(scale, scale);
  g.translate(w/2, h/2);
  let seed = 891;
  function random() { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }
  const tau = Math.PI * 2;
  for(let i=0;i<w*.28;i++){
    const x=(random()-.5)*w, y=(random()-.5)*h;
    g.fillStyle = 'rgba(184,197,255,' + random()*.7 + ')';
    g.beginPath(); g.arc(x,y,random()*.95,0,tau); g.fill();
  }
  g.scale(h/225,h/225);
  g.globalCompositeOperation = 'lighter';
  function glow(x,y,r,color) {
    const grad=g.createRadialGradient(x,y,0,x,y,r);
    grad.addColorStop(0,color); grad.addColorStop(1,'transparent');
    g.fillStyle=grad; g.fillRect(x-r,y-r,2*r,2*r);
  }
  for(let i=0;i<4;i++){
    g.beginPath(); g.ellipse(0,0,144+62*i,34+12*i,-.12+i*.045,0,tau);
    g.strokeStyle='rgba(146,143,245,'+(.24-i*.04)+')';g.lineWidth=.72;g.stroke();
    const a= [3.65, .71, 2.64, 5.86][i];
    const x=(144+62*i)*Math.cos(a),y=(34+12*i)*Math.sin(a),b=-.12+i*.045;
    g.save();g.rotate(b);glow(x,y,9,'#6756c5');glow(x,y,3,'#e1e3ff');g.restore();
  }
  glow(-25,-20,110,'#083d86');glow(29,15,113,'#4e1285');
  for(let i=0;i<170;i++){
    const k=i/170;
    const grad=g.createLinearGradient(-62,-44,58,50);
    grad.addColorStop(0,'rgba(46,189,255,.21)');
    grad.addColorStop(.5,'rgba(60,77,248,.15)');
    grad.addColorStop(1,'rgba(193,83,242,.23)');
    g.strokeStyle=grad;g.lineWidth=.62;g.beginPath();
    for(let n=0;n<=360;n++){
      const a=n*tau/360, r=62+6*Math.cos(3*a+5*k)+4*Math.sin(5*a-4*k);
      const x=r*Math.cos(a), y=r*Math.sin(a);
      const v=.46+.53*Math.cos(k*tau);
      const u=x, t=y*v+12*Math.sin(a*2+5*k)*(1-Math.abs(v));
      const b=k*2.35-.8;
      g.lineTo(u*Math.cos(b)-t*Math.sin(b),t*Math.cos(b)+u*Math.sin(b));
    }
    g.closePath();g.stroke();
  }
  for(let i=0;i<2300;i++){
    const a=tau*random(), r=63+(random()-.5)*(random()*40+4);
    g.fillStyle='rgba(138,162,255,'+random()*.81+')';
    g.fillRect(Math.cos(a)*r,Math.sin(a)*r,random()*1.4,1);
  }
  glow(-39,-42,33,'#047eba');glow(43,27,34,'#692388');
}
new ResizeObserver(paintSky).observe(document.getElementById('sky'));
