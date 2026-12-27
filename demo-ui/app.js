const $ = (id) => document.getElementById(id);
const contract = "agent-search/1";
let selectedUrl = "";

function baseUrl() { return $("apiBase").value.trim().replace(/\/$/, ""); }
function showError(id, error) { const el=$(id); el.textContent=error; el.hidden=false; }
function clearError(id) { $(id).hidden=true; $(id).textContent=""; }
async function api(path, options={}) {
  const response = await fetch(`${baseUrl()}${path}`, { headers:{"Content-Type":"application/json"}, ...options });
  let body; try { body=await response.json(); } catch { body=null; }
  if (!response.ok) throw new Error(body?.error?.message || `Request failed (${response.status})`);
  return body;
}
function busy(id, value) { $(id).hidden=!value; }

async function checkHealth() {
  const status=$("healthStatus"); status.className="status unknown"; status.textContent="Checking…";
  try { const body=await api("/health", {method:"GET"}); status.className="status ok"; status.textContent=body.status === "ok" ? "Server online" : "Unexpected response"; }
  catch (error) { status.className="status bad"; status.textContent="Offline"; }
}
function renderResults(results) {
  const container=$("results"); container.className="results";
  if (!results.length) { container.className="results empty"; container.textContent="No results returned."; return; }
  container.innerHTML=results.map((item,index)=>`<article class="card" data-index="${index}"><h3>${escapeHtml(item.title)}</h3><a>${escapeHtml(item.url)}</a><div class="meta">Trust: ${item.trust} · Date: ${item.date || "unknown"}</div><div class="meta">${escapeHtml(item.why)}</div></article>`).join("");
  [...container.querySelectorAll(".card")].forEach(card=>card.addEventListener("click",()=>inspect(results[Number(card.dataset.index)])));
}
async function search(event) {
  event.preventDefault(); clearError("searchError"); busy("searchLoading",true); $("results").textContent=""; $("results").className="results empty";
  const freshness=$("freshness").value;
  const payload={contract, query:$("query").value.trim(), role:$("role").value.trim() || null, freshness:freshness === "null" ? null : {max_age_days:Number(freshness)}};
  try { const response=await api("/find",{method:"POST",body:JSON.stringify(payload)}); renderResults(response.results || []); }
  catch(error) { showError("searchError",error.message); }
  finally { busy("searchLoading",false); }
}
async function inspect(result) {
  selectedUrl=result.url; $("selectedResult").className="selection"; $("selectedResult").innerHTML=`<strong>${escapeHtml(result.title)}</strong><br><span>${escapeHtml(result.url)}</span>`;
  clearError("inspectError"); busy("inspectLoading",true); $("outline").className="outline empty"; $("outline").textContent=""; $("warnings").innerHTML=""; $("content").className="content empty"; $("content").textContent="Select a slice to view its content.";
  try { const response=await api("/inspect",{method:"POST",body:JSON.stringify({contract,url:result.url,query:$("query").value.trim()})}); renderWarnings(response.warnings); renderOutline(response.outline || []); }
  catch(error) { showError("inspectError",error.message); }
  finally { busy("inspectLoading",false); }
}
function renderWarnings(warnings) { $("warnings").innerHTML=(warnings||[]).map(item=>`<div class="warning"><strong>${escapeHtml(item.code)}</strong>: ${escapeHtml(item.detail)}</div>`).join(""); }
function renderOutline(outline) { const container=$("outline"); container.className="outline"; if(!outline.length){container.className="outline empty";container.textContent="No outline slices returned.";return;} container.innerHTML=outline.map((item,index)=>`<div class="slice" data-index="${index}"><strong>${escapeHtml(item.title)}</strong><span>${escapeHtml(item.kind)} · ${item.tokens} tokens</span></div>`).join(""); [...container.querySelectorAll(".slice")].forEach((el,index)=>el.addEventListener("click",()=>openSlice(outline[index]))); }
async function openSlice(slice) { clearError("openError"); busy("openLoading",true); try { const response=await api("/open",{method:"POST",body:JSON.stringify({contract,url:selectedUrl,slice_id:slice.slice_id})}); $("content").className="content"; $("content").textContent=response.content || ""; renderWarnings(response.warnings); } catch(error){showError("openError",error.message);} finally{busy("openLoading",false);} }
function escapeHtml(value) { return String(value).replace(/[&<>"']/g, char=>({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[char])); }

$("healthButton").addEventListener("click",checkHealth); $("searchForm").addEventListener("submit",search); checkHealth();
