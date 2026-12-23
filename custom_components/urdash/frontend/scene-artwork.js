// Original, decorative scene drawings. The coordinates never represent device readings.
function path(ctx, points, { fill, dash = [] } = {}) {
  const [first, ...rest] = points;
  ctx.setLineDash(dash);
  ctx.beginPath();
  ctx.moveTo(...first);
  for (const point of rest) {
    if (point.length === 6) ctx.bezierCurveTo(...point);
    else ctx.lineTo(...point);
  }
  if (fill) {
    ctx.closePath();
    ctx.fillStyle = fill;
    ctx.fill();
  }
  ctx.stroke();
}

function dot(ctx, x, y, radius, fill) {
  ctx.fillStyle = fill;
  ctx.beginPath();
  ctx.arc(x, y, radius, 0, Math.PI * 2);
  ctx.fill();
}

const DRAW = {
  circuits(ctx, a, b) {
    for (let index = 0; index < 8; index++) {
      const x = 100 + 24 * index, y = 15 + 16 * index;
      ctx.strokeStyle = index % 3 ? a : b;
      path(ctx, [[x,y],[x+64,y],[x+92,y+24],[421,y+24]]);
      dot(ctx,x,y,3,index%3?a:b);
    }
    ctx.strokeStyle = b;
    path(ctx, [[224,161],[224,124],[265,83],[418,83]], {dash:[3,7]});
  },
  worktop(ctx, a, b) {
    const boards = [[102,35,126,92],[237,17,74,123],[321,42,78,100]];
    for (const [x,y,w,h] of boards) {
      ctx.strokeStyle = a;
      ctx.strokeRect(x,y,w,h);
      ctx.strokeStyle = b;
      path(ctx,[[x+8,y+11],[x+w-8,y+11],[x+w-8,y+h-10]]);
      for (let grain=22;grain<h-13;grain+=13) path(ctx,[[x+9,y+grain],[x+w-11,y+grain-5]],{dash:[18,6]});
    }
    dot(ctx,273,27,3,a);
  },
  register(ctx, a, b) {
    ctx.strokeStyle = a;
    path(ctx,[[105,132],[405,132]],{dash:[64,5]});
    for (let x=112;x<408;x+=13) path(ctx,[[x,x%2?125:118],[x,134]]);
    ctx.strokeStyle = b;
    for (let y=26;y<114;y+=17) path(ctx,[[202,y],[256,y],[265,y],[395,y]],{dash:[14,4]});
    ctx.strokeRect(102,24,77,86);
  },
  nightfall(ctx, a, b) {
    ctx.strokeStyle = a;
    path(ctx,[[2,150],[101,109,154,122,213,135],[279,145,353,112,421,125],[422,163],[0,163]],{fill:a});
    ctx.strokeStyle = b;
    path(ctx,[[87,151],[159,143,185,116,258,128],[324,139,381,98,422,106]]);
    path(ctx,[[332,18],[300,23,296,65,326,71],[309,44,330,28,332,18]],{fill:b});
    for (const [x,y] of [[229,27],[268,43],[343,94],[385,15],[154,49]]) dot(ctx,x,y,2,b);
  },
  ripples(ctx, a, b) {
    for (let i=0;i<7;i++) {
      const y=45+i*16;
      ctx.strokeStyle=i%2?a:b;
      path(ctx,[[24,y],[92,y-39,129,y+34,206,y],[273,y-33,318,y+27,422,y]]);
    }
    ctx.strokeStyle=b;
    path(ctx,[[321,12],[340,35,346,52,324,55],[308,57,303,37,321,12]],{fill:b});
  },
  perimeter(ctx, a, b) {
    ctx.strokeStyle=a;
    path(ctx,[[126,122],[126,54],[185,24],[310,24],[373,58],[373,124],[306,145],[195,145],[126,122]],{dash:[7,4]});
    ctx.strokeStyle=b;
    path(ctx,[[184,56],[315,56],[330,83],[296,112],[212,112],[185,87],[184,56]]);
    for (const [x,y] of [[126,54],[310,24],[373,124],[195,145]]) dot(ctx,x,y,4,b);
    for (let i=0;i<7;i++) path(ctx,[[353+i*10,5],[368+i*10,20]]);
  },
  "paper-cut"(ctx, a, b) {
    for (const [x,y,r,ink] of [[148,61,29,a],[234,107,36,b],[324,47,35,a],[371,110,20,b]]) {
      ctx.strokeStyle=ink;
      const star=Array.from({length:10},(_,i)=>{
        const size=i%2?r*.52:r, angle=i*Math.PI/5-Math.PI/2;
        return [x+Math.cos(angle)*size,y+Math.sin(angle)*size];
      });
      path(ctx,[...star,star[0]],{fill:ink});
    }
    for (const [x,y] of [[185,27],[275,45],[315,132],[355,26]]) dot(ctx,x,y,4,b);
  },
  margin(ctx, a, b) {
    ctx.strokeStyle=a;
    path(ctx,[[174,30],[142,30],[142,135],[174,135]]);
    path(ctx,[[371,30],[403,30],[403,135],[371,135]]);
    ctx.strokeStyle=b;
    for (let col=0;col<5;col++) for (let row=0;row<3;row++) {
      ctx.strokeRect(198+col*34,46+row*26,17,12);
    }
    path(ctx,[[266,78],[272,83],[282,73]]);
  },
  terraces(ctx, a, b) {
    for (let i=0;i<6;i++) {
      const y=53+i*18;
      ctx.strokeStyle=i%2?a:b;
      path(ctx,[[13,y+28],[105,y-34,145,y+40,232,y],[312,y-29,362,y-20,424,y+5]]);
    }
    ctx.strokeStyle=b;
    path(ctx,[[321,76],[324,43],[348,21]]);
    path(ctx,[[326,50],[290,52,291,24,313,29],[323,32,326,41,326,50]],{fill:a});
    path(ctx,[[331,43],[335,18,357,14,365,22],[359,35,344,42,331,43]],{fill:b});
  },
  blueprint(ctx, a, b) {
    ctx.strokeStyle=a;
    path(ctx,[[128,34],[359,34],[396,71],[396,145],[131,145],[128,34]]);
    path(ctx,[[208,36],[208,86],[277,86],[277,143]]);
    path(ctx,[[318,37],[318,90],[395,90]]);
    ctx.strokeStyle=b;
    path(ctx,[[111,23],[111,144],[111,155],[407,155]],{dash:[5,6]});
    for (const [x,y] of [[128,34],[208,86],[277,143],[318,90],[396,145]]) dot(ctx,x,y,4,b);
  },
  soundwave(ctx, a, b) {
    ctx.strokeStyle=a;
    for (let i=0;i<29;i++) {
      const x=97+i*11, power=8+Math.abs(Math.sin(i*.71)*Math.cos(i*.17))*57;
      path(ctx,[[x,83-power],[x,83+power]]);
    }
    ctx.strokeStyle=b;
    path(ctx,[[104,105],[167,86,177,30,204,71],[236,132,276,131,299,84],[330,24,356,58,404,81]]);
  },
  inventory(ctx, a, b) {
    ctx.strokeStyle=a;
    for (let i=0;i<5;i++) {
      const y=24+i*27;
      ctx.strokeRect(190,y,14,14);
      path(ctx,[[220,y+9],[395-i%2*24,y+9]],{dash:[14,5]});
    }
    ctx.strokeStyle=b;
    path(ctx,[[192,29],[197,35],[207,21]]);
    path(ctx,[[192,82],[197,88],[207,74]]);
  },
  gauges(ctx, a, b) {
    for (const x of [214,337]) {
      ctx.strokeStyle=a;
      for (let tick=0;tick<11;tick++) {
        const angle=(tick-10)*Math.PI/10;
        path(ctx,[[x+Math.cos(angle)*45,105+Math.sin(angle)*45],[x+Math.cos(angle)*58,105+Math.sin(angle)*58]]);
      }
      ctx.strokeStyle=b;
      path(ctx,[[x-42,111],[x+42,111]]);
      path(ctx,[[x-30,122],[x+30,122]],{dash:[14,3]});
    }
  },
  "open-book"(ctx, a, b) {
    ctx.strokeStyle=a;
    path(ctx,[[124,49],[171,18,217,33,259,55],[312,27,353,32,398,51],[395,133],[342,111,298,114,259,141],[207,114,166,110,124,132],[124,49]],{fill:a});
    ctx.strokeStyle=b;
    path(ctx,[[259,55],[259,141]]);
    for (const y of [70,82,94,106]) {
      path(ctx,[[146,y],[187,y-11,221,y-4,244,y+7]]);
      path(ctx,[[273,y+7],[312,y-7,357,y-4,379,y+4]]);
    }
  },
};

export function sceneArtwork(art, theme) {
  const canvas = document.createElement("canvas");
  canvas.className = "scene-artwork";
  canvas.dataset.motif = art.motif;
  if (art.intensity) canvas.dataset.intensity = art.intensity;
  canvas.setAttribute("aria-hidden", "true");
  canvas.width = 840;
  canvas.height = 320;
  const ctx = canvas.getContext("2d");
  if (!ctx || !Object.hasOwn(DRAW, art.motif)) return canvas;
  ctx.scale(2, 2);
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.lineWidth = 1.6;
  const ink = theme.accentColor ?? "#20666C";
  const wash = theme.presentation?.secondaryColor ?? ink;
  const expressive = art.intensity === "expressive";
  if (expressive) ctx.lineWidth = 2.25;
  DRAW[art.motif](ctx, ink + (expressive ? "9d" : "5c"), wash + (expressive ? "bc" : "93"));
  return canvas;
}
