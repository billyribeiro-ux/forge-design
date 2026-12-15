///<reference types="svelte" />
;function $$render() {

  type Lane = 'rail' | 'road' | 'sea';
  interface Ship { id: string; lane: Lane; origin: string; mode: string; cnee: string; tons: number; seal: string; days: number; }
  const ships: readonly Ship[] = [
    { id: 'PFI-8142', lane: 'rail', origin: 'Ust-Kamenogorsk', mode: 'Rail 40ft', cnee: 'Alpine Freight SpA', tons: 24.5, seal: 'SL-44821', days: 12 },
    { id: 'PFI-8157', lane: 'road', origin: 'Zagreb', mode: 'Reefer 21t', cnee: 'Adriatic Cold', tons: 21.2, seal: 'SL-44908', days: 3 },
    { id: 'PFI-8163', lane: 'sea', origin: 'Piraeus', mode: 'FCL 40HC', cnee: 'Ljubljana Trade', tons: 28.4, seal: 'SL-45012', days: 6 },
    { id: 'PFI-8171', lane: 'rail', origin: 'Duisburg', mode: 'Rail 45ft', cnee: 'FVG Logistics', tons: 26.8, seal: 'SL-45099', days: 9 }
  ];
  let lane = $state<Lane>('rail');
  let query = $state('');
  let picked = $state(0);
  let released = $state(false);

  const rows = $derived(ships.filter((s) => s.lane === lane && (s.id + s.origin + s.cnee).toLowerCase().includes(query.trim().toLowerCase())));
  const cur = $derived(rows[picked] ?? ships.find((s) => s.lane === lane) ?? ships[0]);
  function pick(i: number): void { picked = i; released = false; }
;
async () => {

 { svelteHTML.createElement("main", { "class":`shell`,});
   { svelteHTML.createElement("aside", {   "class":`rail`,"aria-label":`Corridor lanes`,});
     { svelteHTML.createElement("span", { "class":`eyebrow`,});    }
     { svelteHTML.createElement("h1", {});   }
     { svelteHTML.createElement("div", {     "class":`lanes`,"role":`radiogroup`,"aria-label":`Lanes`,});
         for(let l of __sveltets_2_ensureArray((['rail', 'road', 'sea'] as const))){l;
         { svelteHTML.createElement("button", {         "type":`button`,"role":`radio`,"aria-checked":lane === l,"class":['ln', lane === l && 'on'],"onclick":() => { lane = l; picked = 0; released = false; },});l.toUpperCase(); }
      }
     }
     { svelteHTML.createElement("input", {          "type":`search`,"class":`inp`,"bind:value":query,"placeholder":`Search ID, origin, consignee`,"aria-label":`Search manifest`,});/*Ωignore_startΩ*/() => query = __sveltets_2_any(null);/*Ωignore_endΩ*/}
   }

   { svelteHTML.createElement("section", {   "class":`desk`,"aria-label":`Manifest table`,});
     { svelteHTML.createElement("div", { "class":`bar`,}); { svelteHTML.createElement("span", { "class":`eyebrow`,}); lane.toUpperCase(); } { svelteHTML.createElement("span", { "class":`eyebrow`,});rows.length; ships.length;  } }
     { svelteHTML.createElement("div", { "class":`twrap`,});
       { svelteHTML.createElement("table", {});
         { svelteHTML.createElement("thead", {}); { svelteHTML.createElement("tr", {}); { svelteHTML.createElement("th", { "scope":`col`,});  } { svelteHTML.createElement("th", { "scope":`col`,});  } { svelteHTML.createElement("th", { "scope":`col`,});  } { svelteHTML.createElement("th", { "scope":`col`,});  } { svelteHTML.createElement("th", { "scope":`col`,});  } } }
         { svelteHTML.createElement("tbody", {});
              for(let s of __sveltets_2_ensureArray(rows)){let i = 1;s.id;
             { svelteHTML.createElement("tr", {   "class":[picked === i && 'sel'],"onclick":() => pick(i),}); { svelteHTML.createElement("td", {});s.id; } { svelteHTML.createElement("td", {});s.origin; } { svelteHTML.createElement("td", {});s.cnee; } { svelteHTML.createElement("td", {});s.tons.toFixed(1); } { svelteHTML.createElement("td", {});s.days; } }
          }
          if(rows.length === 0){ { svelteHTML.createElement("tr", { "class":`empty`,}); { svelteHTML.createElement("td", { "colspan":5,});     } }}
         }
       }
     }
   }

   { svelteHTML.createElement("aside", {   "class":`insp`,"aria-label":`Customs inspection`,});
     { svelteHTML.createElement("span", { "class":`eyebrow`,});  cur.seal; }
     { svelteHTML.createElement("h2", {});cur.origin;   }
     { svelteHTML.createElement("p", { "class":`note`,});cur.mode;  cur.cnee;  cur.tons.toFixed(1);   cur.days;   }
     { svelteHTML.createElement("div", {   "class":`chips`,"aria-label":`Verification`,});
       { svelteHTML.createElement("span", { "class":`chip`,}); cur.seal; } { svelteHTML.createElement("span", { "class":`chip`,});  } { svelteHTML.createElement("span", {   "class":`chip`,"aria-pressed":released,});released ? 'RELEASED' : 'PENDING'; }
     }
     { svelteHTML.createElement("button", {       "type":`button`,"class":`btn`,"aria-pressed":released,"onclick":() => (released = !released),});released ? 'Revoke Release' : 'Verify & Release'; }
   }
 }


};
return { props: {} as Record<string, never>, exports: {}, bindings: __sveltets_$$bindings(''), slots: {}, events: {} }}
const App__SvelteComponent_ = __sveltets_2_fn_component($$render());
/*Ωignore_startΩ*/type App__SvelteComponent_ = ReturnType<typeof App__SvelteComponent_>;
/*Ωignore_endΩ*/export default App__SvelteComponent_;