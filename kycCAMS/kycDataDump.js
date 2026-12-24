let dumpAll=[];
function dumpTextBoxes(){
    dumpAll.length=0
    
    a=3
    
txara=document.getElementsByClassName("text-grid")
for (i=0; i<txara.length-1; i++)
    {
        txel=txara[i]
        itm=[txel.id, txel.value, txel.style.cssText]
        console.log(JSON.stringify(itm))
        dumpAll.push(itm);
    }

  console.log(JSON.stringify(dumpAll))  
    
}

function fillTextBoxes(){
console.log(dumpAll.length)
for (i=0; i<dumpAll.length; i++)
    {
       ee=dumpAll[i]
      console.log(ee)
       el=document.getElementById(ee[0])
      el.value=ee[1]  
        el.style.cssText=ee[2]
    }

 
    
}

let dumpCheck=[]
function dumpCheckBoxes(){
chekz=document.getElementsByClassName("checkbox")
for (i=0; i<chekz.length; i++)  {
   chk=chekz[i]
  itm=[chk.id, chk.checked, chk.style.top, chk.style.left]
    console.log(JSON.stringify(itm))
   dumpCheck.push(itm) 
} 

   console.log(JSON.stringify(dumpCheck)) 
}

function loadChecks(){
    chekz = checkData[document.getElementById("choosePerson").value]
    for (i=0; i< chekz.length; i++)
    {
       chek= document.getElementById(chekz[i][0]);
       console.log(chek.id + " , " + (chkd=chekz[i][1]))
         chek.checked= chkd
         
         if (chkd){
         frm=document.getElementById("theForm")
         zz=document.createElement("span")
         zz.textContent='\u2714';
         zz.style.position="absolute"
         frm.appendChild(zz)
         zz.style.top=chek.style.top
         zz.style.left=chek.style.left
         zz.style.transform=   " translate(-5px, 10px)";
         zz.style.fontSize="20pt";
         }
    }
    
    
}
