(d=>{
  function unpack(encoded){
    const bytes=atob(encoded),values=[];
    let i=0,slope=0,value=0;
    function get(){
      let total=0,mul=1,b;
      do{
        if(i>=bytes.length)throw Error('Incomplete SPICE trace');
        b=bytes.charCodeAt(i++);
        total+=(b%128)*mul;
        mul*=128;
      }while(b>=128);
      return total;
    }
    while(i<bytes.length){
      const a=get(),count=a===0?get():1;
      slope+=a%2?-(a+1)/2:a/2;
      for(let n=0;n<count;n++)values.push((value+=slope)/10000000);
    }
    if(values.length!==d.n+1)throw Error('SPICE trace length mismatch');
    return values;
  }
  for(const run of Object.values(d.runs))run.y=run.y.map(unpack);
  window.spiceRuns=window.spiceRuns||{};
  window.spiceRuns[d.key]=d;
})({"stop":12,"unit":"µs","n":600,"cursor":150,"controls":[["共用铜阻","mΩ",[0,0.2,0.5]],["拾取电感","nH",[0.1,1,3]]],"signals":[["取样差分","mV","v(diffmv)"],["R5两端","mV","v(ideal)"]],"ref":[0,0],"test":[1,2],"runs":{"00":{"id":"00","deck":"PCB-Way / kelvin / transient\nIdrive 0 tap PWL(0 0 2u 0 4u 8 8u 8 10u 0)\nLpick tap lead 0.1n\nVkelvin lead shunt 0\nR5 shunt 0 2m\nEprobe diffmv 0 tap 0 1000\nEshunt ideal 0 shunt 0 1000\n.control\nset wr_singlescale\nset wr_vecnames\nset numdgt=12\ntran 0.005u 12u 0 0.005u\nwrdata wave.dat v(diffmv) v(ideal)\nquit\n.endc\n.end\n","y":["AGWAzKsF/6PoAwBi/8urBYCk6AMAxgH/y6sFgKToAwBigMyrBf+j6AMAYg==","AGWAqMMBAGP/p8MBAMcB/6fDAQBjgKjDAQBj"]},"01":{"id":"01","deck":"PCB-Way / kelvin / transient\nIdrive 0 tap PWL(0 0 2u 0 4u 8 8u 8 10u 0)\nLpick tap lead 1n\nVkelvin lead shunt 0\nR5 shunt 0 2m\nEprobe diffmv 0 tap 0 1000\nEshunt ideal 0 shunt 0 1000\n.control\nset wr_singlescale\nset wr_vecnames\nset numdgt=12\ntran 0.005u 12u 0 0.005u\nwrdata wave.dat v(diffmv) v(ideal)\nquit\n.endc\n.end\n","y":["AGWAkNYn/+eSJgBi/4/WJ4DokiYAxgH/j9YngOiSJgBigJDWJ//nkiYAYg==","AGWAqMMBAGP/p8MBAMcB/6fDAQBjgKjDAQBj"]},"02":{"id":"02","deck":"PCB-Way / kelvin / transient\nIdrive 0 tap PWL(0 0 2u 0 4u 8 8u 8 10u 0)\nLpick tap lead 3n\nVkelvin lead shunt 0\nR5 shunt 0 2m\nEprobe diffmv 0 tap 0 1000\nEshunt ideal 0 shunt 0 1000\n.control\nset wr_singlescale\nset wr_vecnames\nset numdgt=12\ntran 0.005u 12u 0 0.005u\nwrdata wave.dat v(diffmv) v(ideal)\nquit\n.endc\n.end\n","y":["AGWA4Ptz/7e4cgBi/9/7c4C4uHIAxgH/3/tzgLi4cgBigOD7c/+3uHIAYg==","AGWAqMMBAGP/p8MBAMcB/6fDAQBjgKjDAQBj"]},"10":{"id":"10","deck":"PCB-Way / kelvin / transient\nIdrive 0 tap PWL(0 0 2u 0 4u 8 8u 8 10u 0)\nLpick tap lead 0.1n\nRshared lead shunt 0.2m\nR5 shunt 0 2m\nEprobe diffmv 0 tap 0 1000\nEshunt ideal 0 shunt 0 1000\n.control\nset wr_singlescale\nset wr_vecnames\nset numdgt=12\ntran 0.005u 12u 0 0.005u\nwrdata wave.dat v(diffmv) v(ideal)\nquit\n.endc\n.end\n","y":["AGWAkL8F/6PoAwBi/4+/BYCk6AMAxgH/j78FgKToAwBigJC/Bf+j6AMAYg==","AGWAqMMBAGP/p8MBAMcB/6fDAQBjgKjDAQBj"]},"11":{"id":"11","deck":"PCB-Way / kelvin / transient\nIdrive 0 tap PWL(0 0 2u 0 4u 8 8u 8 10u 0)\nLpick tap lead 1n\nRshared lead shunt 0.2m\nR5 shunt 0 2m\nEprobe diffmv 0 tap 0 1000\nEshunt ideal 0 shunt 0 1000\n.control\nset wr_singlescale\nset wr_vecnames\nset numdgt=12\ntran 0.005u 12u 0 0.005u\nwrdata wave.dat v(diffmv) v(ideal)\nquit\n.endc\n.end\n","y":["AGWA1Okn/+eSJgBi/9PpJ4DokiYAxgH/0+kngOiSJgBigNTpJ//nkiYAYg==","AGWAqMMBAGP/p8MBAMcB/6fDAQBjgKjDAQBj"]},"12":{"id":"12","deck":"PCB-Way / kelvin / transient\nIdrive 0 tap PWL(0 0 2u 0 4u 8 8u 8 10u 0)\nLpick tap lead 3n\nRshared lead shunt 0.2m\nR5 shunt 0 2m\nEprobe diffmv 0 tap 0 1000\nEshunt ideal 0 shunt 0 1000\n.control\nset wr_singlescale\nset wr_vecnames\nset numdgt=12\ntran 0.005u 12u 0 0.005u\nwrdata wave.dat v(diffmv) v(ideal)\nquit\n.endc\n.end\n","y":["AGWApI90/7e4cgBi/6OPdIC4uHIAxgH/o490gLi4cgBigKSPdP+3uHIAYg==","AGWAqMMBAGP/p8MBAMcB/6fDAQBjgKjDAQBj"]},"20":{"id":"20","deck":"PCB-Way / kelvin / transient\nIdrive 0 tap PWL(0 0 2u 0 4u 8 8u 8 10u 0)\nLpick tap lead 0.1n\nRshared lead shunt 0.5m\nR5 shunt 0 2m\nEprobe diffmv 0 tap 0 1000\nEshunt ideal 0 shunt 0 1000\n.control\nset wr_singlescale\nset wr_vecnames\nset numdgt=12\ntran 0.005u 12u 0 0.005u\nwrdata wave.dat v(diffmv) v(ideal)\nquit\n.endc\n.end\n","y":["AGWAttwF/6PoAwBi/7XcBYCk6AMAxgH/tdwFgKToAwBigLbcBf+j6AMAYg==","AGWAqMMBAGP/p8MBAMcB/6fDAQBjgKjDAQBj"]},"21":{"id":"21","deck":"PCB-Way / kelvin / transient\nIdrive 0 tap PWL(0 0 2u 0 4u 8 8u 8 10u 0)\nLpick tap lead 1n\nRshared lead shunt 0.5m\nR5 shunt 0 2m\nEprobe diffmv 0 tap 0 1000\nEshunt ideal 0 shunt 0 1000\n.control\nset wr_singlescale\nset wr_vecnames\nset numdgt=12\ntran 0.005u 12u 0 0.005u\nwrdata wave.dat v(diffmv) v(ideal)\nquit\n.endc\n.end\n","y":["AGWA+oYo/+eSJgBi//mGKIDokiYAxgH/+YYogOiSJgBigPqGKP/nkiYAYg==","AGWAqMMBAGP/p8MBAMcB/6fDAQBjgKjDAQBj"]},"22":{"id":"22","deck":"PCB-Way / kelvin / transient\nIdrive 0 tap PWL(0 0 2u 0 4u 8 8u 8 10u 0)\nLpick tap lead 3n\nRshared lead shunt 0.5m\nR5 shunt 0 2m\nEprobe diffmv 0 tap 0 1000\nEshunt ideal 0 shunt 0 1000\n.control\nset wr_singlescale\nset wr_vecnames\nset numdgt=12\ntran 0.005u 12u 0 0.005u\nwrdata wave.dat v(diffmv) v(ideal)\nquit\n.endc\n.end\n","y":["AGWAyqx0/7e4cgBi/8msdIC4uHIAxgH/yax0gLi4cgBigMqsdP+3uHIAYg==","AGWAqMMBAGP/p8MBAMcB/6fDAQBjgKjDAQBj"]}},"key":"kelvin"});
