const t=globalThis,e=t.ShadowRoot&&(void 0===t.ShadyCSS||t.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,s=Symbol(),i=new WeakMap;let a=class{constructor(t,e,i){if(this._$cssResult$=!0,i!==s)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=t,this.t=e}get styleSheet(){let t=this.o;const s=this.t;if(e&&void 0===t){const e=void 0!==s&&1===s.length;e&&(t=i.get(s)),void 0===t&&((this.o=t=new CSSStyleSheet).replaceSync(this.cssText),e&&i.set(s,t))}return t}toString(){return this.cssText}};const o=(t,...e)=>{const i=1===t.length?t[0]:e.reduce((e,s,i)=>e+(t=>{if(!0===t._$cssResult$)return t.cssText;if("number"==typeof t)return t;throw Error("Value passed to 'css' function must be a 'css' function result: "+t+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(s)+t[i+1],t[0]);return new a(i,t,s)},r=e?t=>t:t=>t instanceof CSSStyleSheet?(t=>{let e="";for(const s of t.cssRules)e+=s.cssText;return(t=>new a("string"==typeof t?t:t+"",void 0,s))(e)})(t):t,{is:n,defineProperty:l,getOwnPropertyDescriptor:p,getOwnPropertyNames:d,getOwnPropertySymbols:h,getPrototypeOf:c}=Object,u=globalThis,g=u.trustedTypes,f=g?g.emptyScript:"",m=u.reactiveElementPolyfillSupport,_=(t,e)=>t,b={toAttribute(t,e){switch(e){case Boolean:t=t?f:null;break;case Object:case Array:t=null==t?t:JSON.stringify(t)}return t},fromAttribute(t,e){let s=t;switch(e){case Boolean:s=null!==t;break;case Number:s=null===t?null:Number(t);break;case Object:case Array:try{s=JSON.parse(t)}catch(t){s=null}}return s}},w=(t,e)=>!n(t,e),x={attribute:!0,type:String,converter:b,reflect:!1,useDefault:!1,hasChanged:w};Symbol.metadata??=Symbol("metadata"),u.litPropertyMetadata??=new WeakMap;let $=class extends HTMLElement{static addInitializer(t){this._$Ei(),(this.l??=[]).push(t)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(t,e=x){if(e.state&&(e.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(t)&&((e=Object.create(e)).wrapped=!0),this.elementProperties.set(t,e),!e.noAccessor){const s=Symbol(),i=this.getPropertyDescriptor(t,s,e);void 0!==i&&l(this.prototype,t,i)}}static getPropertyDescriptor(t,e,s){const{get:i,set:a}=p(this.prototype,t)??{get(){return this[e]},set(t){this[e]=t}};return{get:i,set(e){const o=i?.call(this);a?.call(this,e),this.requestUpdate(t,o,s)},configurable:!0,enumerable:!0}}static getPropertyOptions(t){return this.elementProperties.get(t)??x}static _$Ei(){if(this.hasOwnProperty(_("elementProperties")))return;const t=c(this);t.finalize(),void 0!==t.l&&(this.l=[...t.l]),this.elementProperties=new Map(t.elementProperties)}static finalize(){if(this.hasOwnProperty(_("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(_("properties"))){const t=this.properties,e=[...d(t),...h(t)];for(const s of e)this.createProperty(s,t[s])}const t=this[Symbol.metadata];if(null!==t){const e=litPropertyMetadata.get(t);if(void 0!==e)for(const[t,s]of e)this.elementProperties.set(t,s)}this._$Eh=new Map;for(const[t,e]of this.elementProperties){const s=this._$Eu(t,e);void 0!==s&&this._$Eh.set(s,t)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(t){const e=[];if(Array.isArray(t)){const s=new Set(t.flat(1/0).reverse());for(const t of s)e.unshift(r(t))}else void 0!==t&&e.push(r(t));return e}static _$Eu(t,e){const s=e.attribute;return!1===s?void 0:"string"==typeof s?s:"string"==typeof t?t.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(t=>this.enableUpdating=t),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(t=>t(this))}addController(t){(this._$EO??=new Set).add(t),void 0!==this.renderRoot&&this.isConnected&&t.hostConnected?.()}removeController(t){this._$EO?.delete(t)}_$E_(){const t=new Map,e=this.constructor.elementProperties;for(const s of e.keys())this.hasOwnProperty(s)&&(t.set(s,this[s]),delete this[s]);t.size>0&&(this._$Ep=t)}createRenderRoot(){const s=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return((s,i)=>{if(e)s.adoptedStyleSheets=i.map(t=>t instanceof CSSStyleSheet?t:t.styleSheet);else for(const e of i){const i=document.createElement("style"),a=t.litNonce;void 0!==a&&i.setAttribute("nonce",a),i.textContent=e.cssText,s.appendChild(i)}})(s,this.constructor.elementStyles),s}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(t=>t.hostConnected?.())}enableUpdating(t){}disconnectedCallback(){this._$EO?.forEach(t=>t.hostDisconnected?.())}attributeChangedCallback(t,e,s){this._$AK(t,s)}_$ET(t,e){const s=this.constructor.elementProperties.get(t),i=this.constructor._$Eu(t,s);if(void 0!==i&&!0===s.reflect){const a=(void 0!==s.converter?.toAttribute?s.converter:b).toAttribute(e,s.type);this._$Em=t,null==a?this.removeAttribute(i):this.setAttribute(i,a),this._$Em=null}}_$AK(t,e){const s=this.constructor,i=s._$Eh.get(t);if(void 0!==i&&this._$Em!==i){const t=s.getPropertyOptions(i),a="function"==typeof t.converter?{fromAttribute:t.converter}:void 0!==t.converter?.fromAttribute?t.converter:b;this._$Em=i;const o=a.fromAttribute(e,t.type);this[i]=o??this._$Ej?.get(i)??o,this._$Em=null}}requestUpdate(t,e,s,i=!1,a){if(void 0!==t){const o=this.constructor;if(!1===i&&(a=this[t]),s??=o.getPropertyOptions(t),!((s.hasChanged??w)(a,e)||s.useDefault&&s.reflect&&a===this._$Ej?.get(t)&&!this.hasAttribute(o._$Eu(t,s))))return;this.C(t,e,s)}!1===this.isUpdatePending&&(this._$ES=this._$EP())}C(t,e,{useDefault:s,reflect:i,wrapped:a},o){s&&!(this._$Ej??=new Map).has(t)&&(this._$Ej.set(t,o??e??this[t]),!0!==a||void 0!==o)||(this._$AL.has(t)||(this.hasUpdated||s||(e=void 0),this._$AL.set(t,e)),!0===i&&this._$Em!==t&&(this._$Eq??=new Set).add(t))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(t){Promise.reject(t)}const t=this.scheduleUpdate();return null!=t&&await t,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(const[t,e]of this._$Ep)this[t]=e;this._$Ep=void 0}const t=this.constructor.elementProperties;if(t.size>0)for(const[e,s]of t){const{wrapped:t}=s,i=this[e];!0!==t||this._$AL.has(e)||void 0===i||this.C(e,void 0,s,i)}}let t=!1;const e=this._$AL;try{t=this.shouldUpdate(e),t?(this.willUpdate(e),this._$EO?.forEach(t=>t.hostUpdate?.()),this.update(e)):this._$EM()}catch(e){throw t=!1,this._$EM(),e}t&&this._$AE(e)}willUpdate(t){}_$AE(t){this._$EO?.forEach(t=>t.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(t)),this.updated(t)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(t){return!0}update(t){this._$Eq&&=this._$Eq.forEach(t=>this._$ET(t,this[t])),this._$EM()}updated(t){}firstUpdated(t){}};$.elementStyles=[],$.shadowRootOptions={mode:"open"},$[_("elementProperties")]=new Map,$[_("finalized")]=new Map,m?.({ReactiveElement:$}),(u.reactiveElementVersions??=[]).push("2.1.2");const v=globalThis,y=t=>t,k=v.trustedTypes,A=k?k.createPolicy("lit-html",{createHTML:t=>t}):void 0,S="$lit$",M=`lit$${Math.random().toFixed(9).slice(2)}$`,E="?"+M,P=`<${E}>`,C=document,z=()=>C.createComment(""),H=t=>null===t||"object"!=typeof t&&"function"!=typeof t,T=Array.isArray,R="[ \t\n\f\r]",O=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,U=/-->/g,D=/>/g,L=RegExp(`>|${R}(?:([^\\s"'>=/]+)(${R}*=${R}*(?:[^ \t\n\f\r"'\`<>=]|("|')|))|$)`,"g"),N=/'/g,B=/"/g,j=/^(?:script|style|textarea|title)$/i,F=t=>(e,...s)=>({_$litType$:t,strings:e,values:s}),I=F(1),W=F(2),q=Symbol.for("lit-noChange"),G=Symbol.for("lit-nothing"),V=new WeakMap,X=C.createTreeWalker(C,129);function Z(t,e){if(!T(t)||!t.hasOwnProperty("raw"))throw Error("invalid template strings array");return void 0!==A?A.createHTML(e):e}const J=(t,e)=>{const s=t.length-1,i=[];let a,o=2===e?"<svg>":3===e?"<math>":"",r=O;for(let e=0;e<s;e++){const s=t[e];let n,l,p=-1,d=0;for(;d<s.length&&(r.lastIndex=d,l=r.exec(s),null!==l);)d=r.lastIndex,r===O?"!--"===l[1]?r=U:void 0!==l[1]?r=D:void 0!==l[2]?(j.test(l[2])&&(a=RegExp("</"+l[2],"g")),r=L):void 0!==l[3]&&(r=L):r===L?">"===l[0]?(r=a??O,p=-1):void 0===l[1]?p=-2:(p=r.lastIndex-l[2].length,n=l[1],r=void 0===l[3]?L:'"'===l[3]?B:N):r===B||r===N?r=L:r===U||r===D?r=O:(r=L,a=void 0);const h=r===L&&t[e+1].startsWith("/>")?" ":"";o+=r===O?s+P:p>=0?(i.push(n),s.slice(0,p)+S+s.slice(p)+M+h):s+M+(-2===p?e:h)}return[Z(t,o+(t[s]||"<?>")+(2===e?"</svg>":3===e?"</math>":"")),i]};class K{constructor({strings:t,_$litType$:e},s){let i;this.parts=[];let a=0,o=0;const r=t.length-1,n=this.parts,[l,p]=J(t,e);if(this.el=K.createElement(l,s),X.currentNode=this.el.content,2===e||3===e){const t=this.el.content.firstChild;t.replaceWith(...t.childNodes)}for(;null!==(i=X.nextNode())&&n.length<r;){if(1===i.nodeType){if(i.hasAttributes())for(const t of i.getAttributeNames())if(t.endsWith(S)){const e=p[o++],s=i.getAttribute(t).split(M),r=/([.?@])?(.*)/.exec(e);n.push({type:1,index:a,name:r[2],strings:s,ctor:"."===r[1]?st:"?"===r[1]?it:"@"===r[1]?at:et}),i.removeAttribute(t)}else t.startsWith(M)&&(n.push({type:6,index:a}),i.removeAttribute(t));if(j.test(i.tagName)){const t=i.textContent.split(M),e=t.length-1;if(e>0){i.textContent=k?k.emptyScript:"";for(let s=0;s<e;s++)i.append(t[s],z()),X.nextNode(),n.push({type:2,index:++a});i.append(t[e],z())}}}else if(8===i.nodeType)if(i.data===E)n.push({type:2,index:a});else{let t=-1;for(;-1!==(t=i.data.indexOf(M,t+1));)n.push({type:7,index:a}),t+=M.length-1}a++}}static createElement(t,e){const s=C.createElement("template");return s.innerHTML=t,s}}function Y(t,e,s=t,i){if(e===q)return e;let a=void 0!==i?s._$Co?.[i]:s._$Cl;const o=H(e)?void 0:e._$litDirective$;return a?.constructor!==o&&(a?._$AO?.(!1),void 0===o?a=void 0:(a=new o(t),a._$AT(t,s,i)),void 0!==i?(s._$Co??=[])[i]=a:s._$Cl=a),void 0!==a&&(e=Y(t,a._$AS(t,e.values),a,i)),e}class Q{constructor(t,e){this._$AV=[],this._$AN=void 0,this._$AD=t,this._$AM=e}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(t){const{el:{content:e},parts:s}=this._$AD,i=(t?.creationScope??C).importNode(e,!0);X.currentNode=i;let a=X.nextNode(),o=0,r=0,n=s[0];for(;void 0!==n;){if(o===n.index){let e;2===n.type?e=new tt(a,a.nextSibling,this,t):1===n.type?e=new n.ctor(a,n.name,n.strings,this,t):6===n.type&&(e=new ot(a,this,t)),this._$AV.push(e),n=s[++r]}o!==n?.index&&(a=X.nextNode(),o++)}return X.currentNode=C,i}p(t){let e=0;for(const s of this._$AV)void 0!==s&&(void 0!==s.strings?(s._$AI(t,s,e),e+=s.strings.length-2):s._$AI(t[e])),e++}}class tt{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(t,e,s,i){this.type=2,this._$AH=G,this._$AN=void 0,this._$AA=t,this._$AB=e,this._$AM=s,this.options=i,this._$Cv=i?.isConnected??!0}get parentNode(){let t=this._$AA.parentNode;const e=this._$AM;return void 0!==e&&11===t?.nodeType&&(t=e.parentNode),t}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(t,e=this){t=Y(this,t,e),H(t)?t===G||null==t||""===t?(this._$AH!==G&&this._$AR(),this._$AH=G):t!==this._$AH&&t!==q&&this._(t):void 0!==t._$litType$?this.$(t):void 0!==t.nodeType?this.T(t):(t=>T(t)||"function"==typeof t?.[Symbol.iterator])(t)?this.k(t):this._(t)}O(t){return this._$AA.parentNode.insertBefore(t,this._$AB)}T(t){this._$AH!==t&&(this._$AR(),this._$AH=this.O(t))}_(t){this._$AH!==G&&H(this._$AH)?this._$AA.nextSibling.data=t:this.T(C.createTextNode(t)),this._$AH=t}$(t){const{values:e,_$litType$:s}=t,i="number"==typeof s?this._$AC(t):(void 0===s.el&&(s.el=K.createElement(Z(s.h,s.h[0]),this.options)),s);if(this._$AH?._$AD===i)this._$AH.p(e);else{const t=new Q(i,this),s=t.u(this.options);t.p(e),this.T(s),this._$AH=t}}_$AC(t){let e=V.get(t.strings);return void 0===e&&V.set(t.strings,e=new K(t)),e}k(t){T(this._$AH)||(this._$AH=[],this._$AR());const e=this._$AH;let s,i=0;for(const a of t)i===e.length?e.push(s=new tt(this.O(z()),this.O(z()),this,this.options)):s=e[i],s._$AI(a),i++;i<e.length&&(this._$AR(s&&s._$AB.nextSibling,i),e.length=i)}_$AR(t=this._$AA.nextSibling,e){for(this._$AP?.(!1,!0,e);t!==this._$AB;){const e=y(t).nextSibling;y(t).remove(),t=e}}setConnected(t){void 0===this._$AM&&(this._$Cv=t,this._$AP?.(t))}}class et{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(t,e,s,i,a){this.type=1,this._$AH=G,this._$AN=void 0,this.element=t,this.name=e,this._$AM=i,this.options=a,s.length>2||""!==s[0]||""!==s[1]?(this._$AH=Array(s.length-1).fill(new String),this.strings=s):this._$AH=G}_$AI(t,e=this,s,i){const a=this.strings;let o=!1;if(void 0===a)t=Y(this,t,e,0),o=!H(t)||t!==this._$AH&&t!==q,o&&(this._$AH=t);else{const i=t;let r,n;for(t=a[0],r=0;r<a.length-1;r++)n=Y(this,i[s+r],e,r),n===q&&(n=this._$AH[r]),o||=!H(n)||n!==this._$AH[r],n===G?t=G:t!==G&&(t+=(n??"")+a[r+1]),this._$AH[r]=n}o&&!i&&this.j(t)}j(t){t===G?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,t??"")}}class st extends et{constructor(){super(...arguments),this.type=3}j(t){this.element[this.name]=t===G?void 0:t}}class it extends et{constructor(){super(...arguments),this.type=4}j(t){this.element.toggleAttribute(this.name,!!t&&t!==G)}}class at extends et{constructor(t,e,s,i,a){super(t,e,s,i,a),this.type=5}_$AI(t,e=this){if((t=Y(this,t,e,0)??G)===q)return;const s=this._$AH,i=t===G&&s!==G||t.capture!==s.capture||t.once!==s.once||t.passive!==s.passive,a=t!==G&&(s===G||i);i&&this.element.removeEventListener(this.name,this,s),a&&this.element.addEventListener(this.name,this,t),this._$AH=t}handleEvent(t){"function"==typeof this._$AH?this._$AH.call(this.options?.host??this.element,t):this._$AH.handleEvent(t)}}class ot{constructor(t,e,s){this.element=t,this.type=6,this._$AN=void 0,this._$AM=e,this.options=s}get _$AU(){return this._$AM._$AU}_$AI(t){Y(this,t)}}const rt=v.litHtmlPolyfillSupport;rt?.(K,tt),(v.litHtmlVersions??=[]).push("3.3.3");const nt=globalThis;class lt extends ${constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){const t=super.createRenderRoot();return this.renderOptions.renderBefore??=t.firstChild,t}update(t){const e=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(t),this._$Do=((t,e,s)=>{const i=s?.renderBefore??e;let a=i._$litPart$;if(void 0===a){const t=s?.renderBefore??null;i._$litPart$=a=new tt(e.insertBefore(z(),t),t,void 0,s??{})}return a._$AI(t),a})(e,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return q}}lt._$litElement$=!0,lt.finalized=!0,nt.litElementHydrateSupport?.({LitElement:lt});const pt=nt.litElementPolyfillSupport;pt?.({LitElement:lt}),(nt.litElementVersions??=[]).push("4.2.2");const dt=new Set(["unknown","unavailable","","none"]);function ht(t,e){if(!t||!e)return;const s=t.states[e];return s&&!dt.has(s.state)?s:void 0}function ct(t,e){const s=ht(t,e);if(!s)return null;const i=Number(s.state);return Number.isFinite(i)?i:null}function ut(t,e){const s=ht(t,e);return s?"on"===s.state||"off"!==s.state&&null:null}async function gt(t,e,s,i){const a=e.filter(Boolean);if(!a.length)return{};return await t.callWS({type:"history/history_during_period",start_time:s.toISOString(),end_time:i.toISOString(),entity_ids:a,minimal_response:!0,no_attributes:!0,significant_changes_only:!1})||{}}function ft(t){const e=[];for(const s of t||[]){if(dt.has(s.s))continue;const t=Number(s.s);Number.isFinite(t)&&e.push({t:1e3*s.lu,v:t})}return e}function mt(t,e,s=t=>"on"===t){const i=[];let a=null;for(const e of t||[]){const t=1e3*e.lu,o=s(e.s);o&&null===a&&(a=t),o||null===a||(i.push({start:a,end:t}),a=null)}return null!==a&&i.push({start:a,end:e}),i}function _t(t,e,s=240){if(t.length<=s)return t;const i=(e.end-e.start)/s,a=[];let o=0;for(let r=0;r<s;r++){const s=e.start+(r+1)*i;let n=0,l=0,p=1/0,d=-1/0;for(;o<t.length&&t[o].t<s;){const e=t[o].v;n+=e,l++,e<p&&(p=e),e>d&&(d=e),o++}l&&a.push({t:s-i/2,v:n/l,lo:p,hi:d})}return a}async function bt(t,e,s,i,a,o){const r=e.filter(Boolean);if(!r.length)return{};return await t.callWS({type:"recorder/statistics_during_period",start_time:s.toISOString(),end_time:i.toISOString(),statistic_ids:r,period:a,types:o})||{}}function wt(t){const e=[];for(const s of t||[])null!==s.change&&void 0!==s.change&&e.push({t:s.start,v:Math.max(s.change,0)});return e}function xt(t,e){let s=null,i=1/0;for(const a of t){const t=Math.abs(a.t-e);t<i&&(i=t,s=a)}return s}function $t(t,e){if(!t)return e;const[s,i,a]=t.split(":").map(Number);return Number.isFinite(s)?s+(i||0)/60+(a||0)/3600:e}class vt extends lt{constructor(){super(...arguments),this._failed=!1,this._loading=!1,this._retryAt=0}extraEntities(){return[]}poolReady(){}willUpdate(t){if(t.has("_config")){const t="auto"===this._config?.theme?"auto":"glass";this.getAttribute("theme")!==t&&this.setAttribute("theme",t)}this._maybeLoad()}shouldUpdate(t){if(t.size>1||!t.has("hass"))return!0;const e=t.get("hass");if(!e||!this.hass||!this._pool)return!0;if(e.locale?.language!==this.hass.locale?.language)return!0;const s=[...Object.values(this._pool.entities),...Object.values(this._pool.sources),...this.extraEntities()];for(const t of s)if(t&&e.states[t]!==this.hass.states[t])return!0;return!1}_maybeLoad(){if(!this.hass||!this._config||this._loading)return;const t=this._config.entry_id||null;this._pool&&this._loadedEntry===t||this._failed&&this._loadedEntry===t&&Date.now()<this._retryAt||(this._loading=!0,this._loadedEntry=t,function(t,e){const s={type:"poolwise/config"};return e&&(s.entry_id=e),t.callWS(s)}(this.hass,t||void 0).then(t=>{this._pool=t,this._failed=!1,this.poolReady()}).catch(()=>{this._pool=void 0,this._failed=!0,this._retryAt=Date.now()+3e4,window.setTimeout(()=>this.requestUpdate(),30100)}).finally(()=>{this._loading=!1}))}eid(t){return this._pool?.entities[t]}entity(t){return ht(this.hass,this.eid(t))}value(t){return ct(this.hass,this.eid(t))}on(t){return ut(this.hass,this.eid(t))}stateText(t){const e=this.entity(t);if(!e)return null;try{return this.hass?.formatEntityState?.(e)??e.state}catch{return e.state}}}vt.properties={hass:{attribute:!1},_config:{state:!0},_pool:{state:!0},_failed:{state:!0}};const yt={loading:"Loading PoolWise…",error:"PoolWise is not available",error_hint:"Check that the integration is set up and loaded.",water:"Water",air:"Air",stale:"old reading",pump_on:"Pump running",pump_off:"Pump stopped",pump_unknown:"Pump unknown",boost:"Boost",boost_start:"Boost {hours} h",boost_cancel:"Cancel boost",boost_left:"{time} left",urgency:"Urgent",interlock:"Dosing without flow",ph:"pH",orp:"ORP",setpoint:"setpoint",filtration:"Filtration today",done:"Done",solar:"Solar",grid:"Grid",pending:"Pending",deadline:"Deadline",hours_of:"{done} of {target} h",hours_max:"max {max} h",acid:"Acid",chlorine:"Chlorine",days_left:"{days} d left",low:"low",empty:"empty",blocked:"blocked",probes:"Probes",probe_ph:"pH probe",probe_orp:"ORP probe",confidence_high:"High confidence",confidence_medium:"Medium confidence",confidence_low:"Low confidence",recalibrate_in:"recalibrate in {days} d",recalibrate_overdue:"recalibration {days} d overdue",life_left:"{percent} % life",model:"Model",model_learning:"Learning",temperature:"Temperature",consumption:"Product dosed",filtration_hours:"Filtration hours per day",dose:"dose",average:"average",pump_running_band:"pump running",ideal_band:"ideal band",no_data:"No data in this range",range_24h:"24 h",range_7d:"7 d",range_30d:"30 d",range_1y:"1 year",charts_title:"Pool charts",ed_entry:"PoolWise entry",ed_title:"Title",ed_theme:"Style",ed_theme_glass:"Dark glass",ed_theme_auto:"Follow the Home Assistant theme",ed_range:"Default range",ed_show_pool:"Pool",ed_show_gauges:"pH and ORP gauges",ed_show_sparklines:"24 h mini charts",ed_show_timeline:"Filtration plan",ed_show_bottles:"Bottles",ed_show_probes:"Probes",ed_show_explanation:"What it is doing and why",ed_show_ph:"pH",ed_show_orp:"ORP",ed_show_temperature:"Temperature",ed_show_consumption:"Product dosed",ed_show_filtration:"Filtration hours",ed_sections:"Sections",ed_only_entry:"(the only pool)"},kt={loading:"Cargando PoolWise…",error:"PoolWise no está disponible",error_hint:"Comprueba que la integración está configurada y cargada.",water:"Agua",air:"Aire",stale:"lectura antigua",pump_on:"Bomba en marcha",pump_off:"Bomba parada",pump_unknown:"Bomba desconocida",boost:"Boost",boost_start:"Boost {hours} h",boost_cancel:"Cancelar Boost",boost_left:"quedan {time}",urgency:"Urgente",interlock:"Dosificación sin caudal",ph:"pH",orp:"ORP",setpoint:"consigna",filtration:"Filtrado de hoy",done:"Hecho",solar:"Solar",grid:"Red",pending:"Pendiente",deadline:"Hora límite",hours_of:"{done} de {target} h",hours_max:"máx. {max} h",acid:"Ácido",chlorine:"Cloro",days_left:"{days} d restantes",low:"baja",empty:"vacía",blocked:"bloqueado",probes:"Sondas",probe_ph:"Sonda de pH",probe_orp:"Sonda de ORP",confidence_high:"Confianza alta",confidence_medium:"Confianza media",confidence_low:"Confianza baja",recalibrate_in:"recalibrar en {days} d",recalibrate_overdue:"recalibración atrasada {days} d",life_left:"{percent} % de vida",model:"Modelo",model_learning:"Aprendiendo",temperature:"Temperatura",consumption:"Producto dosificado",filtration_hours:"Horas de filtrado por día",dose:"dosis",average:"media",pump_running_band:"bomba en marcha",ideal_band:"banda ideal",no_data:"Sin datos en este rango",range_24h:"24 h",range_7d:"7 d",range_30d:"30 d",range_1y:"1 año",charts_title:"Gráficas de la piscina",ed_entry:"Entrada de PoolWise",ed_title:"Título",ed_theme:"Estilo",ed_theme_glass:"Cristal oscuro",ed_theme_auto:"Seguir el tema de Home Assistant",ed_range:"Rango por defecto",ed_show_pool:"Piscina",ed_show_gauges:"Indicadores de pH y ORP",ed_show_sparklines:"Minigráficas de 24 h",ed_show_timeline:"Plan de filtrado",ed_show_bottles:"Garrafas",ed_show_probes:"Sondas",ed_show_explanation:"Qué está haciendo y por qué",ed_show_ph:"pH",ed_show_orp:"ORP",ed_show_temperature:"Temperatura",ed_show_consumption:"Producto dosificado",ed_show_filtration:"Horas de filtrado",ed_sections:"Secciones",ed_only_entry:"(la única piscina)"};function At(t){return t?.locale?.language||t?.language||"en"}function St(t){return At(t).toLowerCase().startsWith("es")}function Mt(t,e,s={}){let i=(St(t)?kt:yt)[e]??yt[e]??e;for(const[t,e]of Object.entries(s))i=i.replace(`{${t}}`,String(e));return i}function Et(t,e,s=1){if(null==e||!Number.isFinite(e))return"—";const i=e.toFixed(s);return St(t)?i.replace(".",","):i}const Pt=o`
  :host {
    display: block;
    container-type: inline-size;
    --pw-bg: linear-gradient(
      150deg,
      rgba(16, 34, 54, 0.78) 0%,
      rgba(8, 20, 36, 0.7) 55%,
      rgba(6, 26, 40, 0.74) 100%
    );
    --pw-border: rgba(94, 234, 255, 0.28);
    --pw-shadow:
      0 0 0 1px rgba(94, 234, 255, 0.05), 0 10px 40px rgba(0, 0, 0, 0.35),
      0 0 34px rgba(0, 229, 255, 0.1), inset 0 1px 0 rgba(255, 255, 255, 0.08);
    --pw-blur: blur(18px) saturate(140%);
    --pw-text: #eaf7ff;
    --pw-muted: rgba(226, 243, 255, 0.62);
    --pw-faint: rgba(226, 243, 255, 0.14);
    --pw-panel: rgba(255, 255, 255, 0.045);
    --pw-panel-border: rgba(255, 255, 255, 0.07);
    --pw-accent: #5eeaff;
    --pw-ok: #4ade80;
    --pw-warn: #fbbf24;
    --pw-bad: #fb7185;
    --pw-solar: #fbbf24;
    --pw-grid: #a78bfa;
    --pw-acid: #fb923c;
    --pw-chlorine: #34d399;
    --pw-air: #fda4af;
    --pw-radius: 22px;
  }
  :host([theme="auto"]) {
    --pw-bg: var(--ha-card-background, var(--card-background-color, #fff));
    --pw-border: var(--ha-card-border-color, var(--divider-color, #e0e0e0));
    --pw-shadow: var(--ha-card-box-shadow, none);
    --pw-blur: none;
    --pw-text: var(--primary-text-color, #1c1c1c);
    --pw-muted: var(--secondary-text-color, #6b7280);
    --pw-faint: var(--divider-color, rgba(0, 0, 0, 0.12));
    --pw-panel: rgba(127, 127, 127, 0.08);
    --pw-panel-border: rgba(127, 127, 127, 0.14);
    --pw-accent: var(--primary-color, #03a9f4);
    --pw-ok: var(--success-color, #2e9e5b);
    --pw-warn: var(--warning-color, #e59a00);
    --pw-bad: var(--error-color, #db4437);
    --pw-solar: #e8a400;
    --pw-grid: #7c5cd6;
    --pw-acid: #e06b12;
    --pw-chlorine: #12a37a;
    --pw-air: #e0607a;
    --pw-radius: var(--ha-card-border-radius, 12px);
  }
  ha-card {
    display: block;
    position: relative;
    overflow: hidden;
    box-sizing: border-box;
    height: 100%;
    padding: 16px;
    color: var(--pw-text);
    background: var(--pw-bg);
    border: 1px solid var(--pw-border);
    border-radius: var(--pw-radius);
    box-shadow: var(--pw-shadow);
    -webkit-backdrop-filter: var(--pw-blur);
    backdrop-filter: var(--pw-blur);
    font-family: var(
      --paper-font-body1_-_font-family,
      var(--ha-font-family-body, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif)
    );
  }
  .panel {
    background: var(--pw-panel);
    border: 1px solid var(--pw-panel-border);
    border-radius: 16px;
    padding: 12px;
    min-width: 0;
  }
  .label {
    font-size: 11px;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--pw-muted);
    font-weight: 600;
  }
  .muted {
    color: var(--pw-muted);
  }
  .header {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 12px;
    min-width: 0;
  }
  .title {
    font-size: 18px;
    font-weight: 650;
    letter-spacing: 0.01em;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    flex: 1 1 auto;
    min-width: 0;
  }
  .chip {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 600;
    white-space: nowrap;
    background: var(--pw-panel);
    border: 1px solid var(--pw-panel-border);
    color: var(--pw-text);
  }
  .chip.ok {
    color: var(--pw-ok);
    border-color: color-mix(in srgb, var(--pw-ok) 40%, transparent);
  }
  .chip.accent {
    color: var(--pw-accent);
    border-color: color-mix(in srgb, var(--pw-accent) 40%, transparent);
  }
  .chip.warn {
    color: var(--pw-warn);
    border-color: color-mix(in srgb, var(--pw-warn) 45%, transparent);
  }
  .chip.bad {
    color: var(--pw-bad);
    border-color: color-mix(in srgb, var(--pw-bad) 50%, transparent);
    background: color-mix(in srgb, var(--pw-bad) 12%, transparent);
  }
  .dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: currentColor;
    box-shadow: 0 0 8px currentColor;
    flex: none;
  }
  .message {
    padding: 28px 12px;
    text-align: center;
    color: var(--pw-muted);
  }
  .message b {
    display: block;
    color: var(--pw-text);
    margin-bottom: 4px;
  }
`,Ct=36e5,zt=864e5,Ht=3e5,Tt=["24h","7d","30d","1y"],Rt={"24h":{length:zt,lines:null,history:!0,doses:"hour",bars:"hour",barMs:Ct,filtration:"day",filtrationLength:7*zt},"7d":{length:7*zt,lines:"5minute",history:!0,doses:"hour",bars:"day",barMs:zt,filtration:"day",filtrationLength:7*zt},"30d":{length:30*zt,lines:"hour",history:!1,doses:"hour",bars:"day",barMs:zt,filtration:"day",filtrationLength:30*zt},"1y":{length:365*zt,lines:"day",history:!1,doses:"day",bars:"week",barMs:7*zt,filtration:"week",filtrationLength:365*zt}};function Ot(t,e,s=4){const i=(e-t||1)/s,a=10**Math.floor(Math.log10(i)),o=[1,2,2.5,5,10].map(t=>t*a).find(t=>t>=i)??i,r=[];for(let s=Math.ceil(t/o)*o;s<=e+1e-6*o;s+=o)r.push(Number(s.toFixed(6)));return r}function Ut(t){const e=t.length>1?Math.abs(t[1]-t[0]):1;return e>=1?0:e>=.1?1:2}class Dt extends vt{constructor(){super(...arguments),this._range="24h",this._hover=null,this._width=0,this._busy=!1,this._loadedAt=0,this._request=0}static getConfigElement(){return document.createElement("poolwise-chart-card-editor")}static getStubConfig(){return{theme:"glass",range:"24h"}}setConfig(t){if(!t)throw new Error("Invalid configuration");const e=this._config?.range;this._config={...t},t.range&&t.range!==e&&Tt.includes(t.range)&&(this._range=t.range,this._loadedAt=0)}getCardSize(){return 12}getGridOptions(){return{columns:12,min_columns:6,rows:"auto",min_rows:4}}connectedCallback(){super.connectedCallback(),this._timer=window.setInterval(()=>this._load(),6e4),this._resize=new ResizeObserver(t=>{const e=Math.floor(t[0].contentRect.width);e&&Math.abs(e-this._width)>4&&(this._width=e)}),this._resize.observe(this)}disconnectedCallback(){super.disconnectedCallback(),window.clearInterval(this._timer),this._resize?.disconnect()}poolReady(){this._loadedAt=0,this._load()}extraEntities(){return[]}shouldUpdate(t){if(1===t.size&&t.has("hass")&&this._pool){const e=t.get("hass");return e?.locale?.language!==this.hass?.locale?.language}return!0}_show(t){return!1!==this._config?.[t]}_setRange(t){t!==this._range&&(this._range=t,this._hover=null,this._loadedAt=0,this._load())}async _load(){const t=this.hass,e=this._pool;if(!t||!e)return;const s=Date.now();if(s-this._loadedAt<Ht)return;this._loadedAt=s;const i=++this._request,a=this._range,o=Rt[a],r={start:s-o.length,end:s},n=new Date(r.start),l=new Date(s),p=e.entities,d=e.sources.air_temperature||"",h=[p.ph,p.orp,p.water_temperature,d].filter(Boolean);this._busy=!0;try{const e=o.history?[p.pump_running,p.acid_dosed_today,p.chlorine_dosed_today,...o.lines?[]:h]:[],c=new Date(s);c.setHours(24,0,0,0);const u="hour"===o.bars?Math.ceil(s/Ct)*Ct:c.getTime(),g={start:u-o.length,end:u},f={start:c.getTime()-o.filtrationLength,end:c.getTime()},[m,_,b,w,x]=await Promise.all([e.length?gt(t,e,n,l):Promise.resolve({}),o.lines?bt(t,h,n,l,o.lines,["mean","min","max"]):Promise.resolve({}),o.history?Promise.resolve({}):bt(t,[p.acid_consumed,p.chlorine_consumed],n,l,o.doses,["change"]),bt(t,[p.acid_consumed,p.chlorine_consumed],new Date(g.start),l,o.bars,["change"]),bt(t,[p.filtered_hours_today],new Date(f.start),l,o.filtration,["change","max"])]);if(i!==this._request)return;const $=m,v=t=>t?o.lines?function(t){const e=[];for(const s of t||[])null!==s.mean&&void 0!==s.mean&&e.push({t:(s.start+s.end)/2,v:s.mean,lo:s.min??void 0,hi:s.max??void 0});return e}(_[t]):_t(ft($[t]),r,288):[],y=(t,e)=>o.history?function(t,e=1){const s=[];for(let i=1;i<t.length;i++){const a=t[i].v-t[i-1].v;if(a>=e){const e=s[s.length-1];e&&t[i].t-e.t<6e5?e.v+=a:s.push({t:t[i].t,v:a})}}return s}(ft($[t])):wt(b[e]).filter(t=>t.v>=1),k="week"===o.filtration?7:1;this._data={range:a,span:r,ph:v(p.ph),orp:v(p.orp),water:v(p.water_temperature),air:v(d),pump:o.history?mt($[p.pump_running],s):[],acidDoses:y(p.acid_dosed_today,p.acid_consumed),chlorineDoses:y(p.chlorine_dosed_today,p.chlorine_consumed),acidUse:wt(w[p.acid_consumed]),chlorineUse:wt(w[p.chlorine_consumed]),filtration:(x[p.filtered_hours_today]||[]).map(t=>{const e=1===k?t.max??t.change:t.change??7*t.max;return{t:t.start,v:Math.max(Number(e)||0,0)/k}}),filtrationSpan:f,barSpan:g}}catch{i===this._request&&(this._loadedAt=s-Ht+3e4)}finally{i===this._request&&(this._busy=!1)}}render(){if(!this._config||!this.hass)return I``;const t=this.hass;if(!this._pool)return I`<ha-card>
        <div class="message">
          ${this._failed?I`<b>${Mt(t,"error")}</b>${Mt(t,"error_hint")}`:Mt(t,"loading")}
        </div>
      </ha-card>`;const e=this._data&&this._data.range===this._range?this._data:void 0,s=this._pool.settings;return I`<ha-card>
      <div class="header">
        <div class="title">${this._config.title||Mt(t,"charts_title")}</div>
        <div class="ranges ${this._busy?"busy":""}" role="tablist">
          ${Tt.map(e=>I`<button
                role="tab"
                class=${e===this._range?"selected":""}
                aria-selected=${e===this._range}
                @click=${()=>this._setRange(e)}
              >
                ${Mt(t,`range_${e}`)}
              </button>`)}
        </div>
      </div>
      ${e&&this._width?I`
            ${this._show("show_ph")?this._linePanel(e,Mt(t,"ph"),[{points:e.ph,colour:"var(--pw-accent)",label:Mt(t,"ph"),decimals:2,unit:""}],s.ph,e.acidDoses,"acid"):G}
            ${this._show("show_orp")?this._linePanel(e,Mt(t,"orp"),[{points:e.orp,colour:"var(--pw-accent)",label:Mt(t,"orp"),decimals:0,unit:" mV"}],s.orp,e.chlorineDoses,"chlorine"):G}
            ${this._show("show_temperature")?this._linePanel(e,Mt(t,"temperature"),[{points:e.water,colour:"var(--pw-accent)",label:Mt(t,"water"),decimals:1,unit:" °C"},{points:e.air,colour:"var(--pw-air)",label:Mt(t,"air"),decimals:1,unit:" °C"}]):G}
            <div class="bars-row">
              ${this._show("show_consumption")?this._consumptionPanel(e):G}
              ${this._show("show_filtration")?this._filtrationPanel(e):G}
            </div>
          `:I`<div class="message">${Mt(t,"loading")}</div>`}
    </ha-card>`}_timeTicks(t,e,s){const i=At(this.hass),a=[],o=new Date(t.start),r=Math.max(Math.floor(s/64),2);if("24h"===e){const e=r>=8?3:r>=4?6:12;o.setMinutes(0,0,0),o.setHours(Math.ceil((o.getHours()+.01)/e)*e);for(let s=o.getTime();s<=t.end;s+=e*Ct)a.push({t:s,label:`${String(new Date(s).getHours()).padStart(2,"0")}:00`})}else if("7d"===e||"30d"===e){const s="7d"===e?7:30,n=Math.max(Math.ceil(s/r),1);o.setHours(0,0,0,0),o.getTime()<t.start&&o.setDate(o.getDate()+1);for(let s=0;o.getTime()<t.end;s++)s%n===0&&a.push({t:o.getTime(),label:"7d"===e?o.toLocaleDateString(i,{weekday:"short",day:"numeric"}):o.toLocaleDateString(i,{day:"numeric",month:"short"})}),o.setDate(o.getDate()+1)}else{const e=r>=12?1:r>=6?2:3;o.setDate(1),o.setHours(0,0,0,0),o.setMonth(o.getMonth()+1);for(let s=0;o.getTime()<=t.end;s++)s%e===0&&a.push({t:o.getTime(),label:o.toLocaleDateString(i,{month:"short"})}),o.setMonth(o.getMonth()+1)}return a}_formatTime(t,e){const s=At(this.hass),i=new Date(t);return"1y"===e?i.toLocaleDateString(s,{day:"numeric",month:"short",year:"numeric"}):i.toLocaleString(s,{weekday:"24h"===e?void 0:"short",day:"24h"===e?void 0:"numeric",month:"30d"===e?"short":void 0,hour:"2-digit",minute:"2-digit"})}_pointer(t,e,s){const i=t.currentTarget.getBoundingClientRect(),a=t.clientX-i.left,o=e.width-e.left-e.right,r=Math.min(Math.max((a-e.left)/o,0),1);this._hover=s.start+r*(s.end-s.start)}_linePanel(t,e,s,i,a=[],o){const r=this.hass,n=t.span,l={width:Math.max(this._width-34,200),height:150,left:38,right:8,top:8,bottom:20},{width:p,height:d,left:h,right:c,top:u,bottom:g}=l,f=p-h-c,m=d-u-g,_=s.flatMap(t=>t.points),b=_.length<2;let w=b?0:Math.min(..._.map(t=>t.lo??t.v)),x=b?1:Math.max(..._.map(t=>t.hi??t.v));if(i){const t=.5*(i.band_high-i.band_low);w=Math.min(w,i.band_low-t),x=Math.max(x,i.band_high+t)}const $=.08*(x-w)||.5;w-=$,x+=$;const v=t=>h+(t-n.start)/(n.end-n.start)*f,y=t=>u+m-(t-w)/(x-w)*m,k=Ot(w,x,4),A=Ut(k),S=this._timeTicks(n,t.range,f),M=Math.max(...a.map(t=>t.v),1),E=a.length>40,P=a.length>240?[]:a,C=this._hover,z=null===C?[]:s.map(t=>({series:t,point:xt(t.points,C)})).filter(t=>null!==t.point),H=null===C?null:xt(a,C),T=H&&null!==C&&Math.abs(H.t-C)<(n.end-n.start)/60?H:null;return I`<div class="panel chart">
      <div class="chart-head">
        <span class="label">${e}</span>
        <span class="chart-legend">
          ${s.length>1?s.map(t=>I`<span><i class="key" style="background:${t.colour}"></i>${t.label}</span>`):G}
          ${i?I`<span><i class="key band-key"></i>${Mt(r,"ideal_band")}</span>`:G}
          ${o&&P.length?I`<span><i class="key dose-key ${o}"></i>${Mt(r,"dose")} ${Mt(r,o).toLowerCase()}</span>`:G}
          ${t.pump.length?I`<span><i class="key pump-key"></i>${Mt(r,"pump_running_band")}</span>`:G}
        </span>
      </div>
      <div class="chart-body">
        <svg
          width=${p}
          height=${d}
          viewBox="0 0 ${p} ${d}"
          @pointermove=${t=>this._pointer(t,l,n)}
          @pointerdown=${t=>this._pointer(t,l,n)}
          @pointerleave=${()=>this._hover=null}
        >
          ${t.pump.map(t=>W`<rect class="pump-stripe" x=${v(Math.max(t.start,n.start))} y=${u} width=${Math.max(v(t.end)-v(Math.max(t.start,n.start)),.5)} height=${m} />`)}
          ${i?W`<rect class="ideal" x=${h} y=${y(i.band_high)} width=${f} height=${Math.max(y(i.band_low)-y(i.band_high),0)} rx="3" />
                <line class="target" x1=${h} x2=${h+f} y1=${y(i.setpoint)} y2=${y(i.setpoint)} />`:G}
          ${k.map(t=>W`<line class="grid-line" x1=${h} x2=${h+f} y1=${y(t)} y2=${y(t)} />
                <text class="axis" x=${h-6} y=${y(t)+3.5} text-anchor="end">${Et(r,t,A)}</text>`)}
          ${S.map(t=>W`<line class="grid-line x" x1=${v(t.t)} x2=${v(t.t)} y1=${u} y2=${u+m} />
                <text class="axis" x=${v(t.t)} y=${d-5} text-anchor="middle">${t.label}</text>`)}
          ${P.map(t=>{const e=(E?3:4)+(E?3:6)*Math.sqrt(t.v/M),s=v(t.t),i=u+m;return W`<path class="dose-mark ${o??""}" d="M${s-e/2} ${i} L${s} ${i-e} L${s+e/2} ${i} Z" />
              ${E?G:W`<line class="dose-line ${o??""}" x1=${s} x2=${s} y1=${u} y2=${i-e} />`}`})}
          ${s.map(e=>{const s=(e=>{const s=e.filter(t=>void 0!==t.lo&&void 0!==t.hi);if(s.length<2||"24h"===t.range)return"";const i=s.map((t,e)=>`${e?"L":"M"}${v(t.t).toFixed(1)} ${y(t.hi).toFixed(1)}`),a=s.slice().reverse().map(t=>`L${v(t.t).toFixed(1)} ${y(t.lo).toFixed(1)}`);return`${i.join(" ")} ${a.join(" ")} Z`})(e.points);return W`${s?W`<path class="envelope" d=${s} fill=${e.colour} />`:G}
              <path class="line" d=${(t=>{let e="",s=0;const i=Math.max((n.end-n.start)/40,72e5);for(const a of t)e+=`${e&&a.t-s<i?"L":"M"}${v(a.t).toFixed(1)} ${y(a.v).toFixed(1)} `,s=a.t;return e})(e.points)} stroke=${e.colour} />`})}
          ${b?W`<text class="axis" x=${h+f/2} y=${u+m/2} text-anchor="middle">${Mt(r,"no_data")}</text>`:G}
          ${null!==C?W`<line class="cross" x1=${v(C)} x2=${v(C)} y1=${u} y2=${u+m} />
                ${z.map(t=>W`<circle class="cross-dot" cx=${v(t.point.t)} cy=${y(t.point.v)} r="4" stroke=${t.series.colour} />`)}`:G}
        </svg>
        ${null!==C&&z.length?I`<div class="tip ${v(C)>p/2?"left":""}" style="left:${v(C)}px">
              <b>${this._formatTime(C,t.range)}</b>
              ${z.map(t=>I`<span><i class="key" style="background:${t.series.colour}"></i>${t.series.label}
                    ${Et(r,t.point.v,t.series.decimals)}${t.series.unit}</span>`)}
              ${T&&o?I`<span><i class="key dose-key ${o}"></i>${Mt(r,"dose")} ${Et(r,T.v,0)} mL</span>`:G}
            </div>`:G}
      </div>
    </div>`}_barsPanel(t,e,s,i,a,o,r,n,l=!1){const p=this.hass,d=Math.max(this._width-34,200),h=this._width>=560,c=n&&h?Math.floor((d-12)/2)-26:d,u=130,g=38,f=c-g-8,m=102,_=a.flatMap(t=>t.points),b=1.12*Math.max(..._.map(t=>t.v),0)||1,w=t=>g+(t-e.start)/(e.end-e.start)*f,x=t=>110-t/b*m,$=Ot(0,b,3),v=Ut($),y=Math.max(s/(e.end-e.start)*f,2),k=Math.max(.72*y/a.length,1),A=this._timeTicks(e,i,f);return I`<div class="panel chart">
      <div class="chart-head">
        <span class="label">${t}</span>
        <span class="chart-legend">
          ${a.map(t=>I`<span><i class="key" style="background:${t.colour}"></i>${t.label}
                <b>${this._amount((t=>{const e=t.reduce((t,e)=>t+e.v,0);return l?t.length?e/t.length:0:e})(t.points),r,o)}</b></span>`)}
        </span>
      </div>
      <div class="chart-body">
        <svg width=${c} height=${u} viewBox="0 0 ${c} ${u}">
          ${$.map(t=>W`<line class="grid-line" x1=${g} x2=${g+f} y1=${x(t)} y2=${x(t)} />
                <text class="axis" x=${32} y=${x(t)+3.5} text-anchor="end">${Et(p,t,v)}</text>`)}
          ${A.map(t=>W`<text class="axis" x=${w(t.t)+(s===zt?y/2:0)} y=${125} text-anchor="middle">${t.label}</text>`)}
          ${a.map((t,a)=>t.points.filter(t=>t.v>0&&t.t+s>e.start).map(e=>{const s=w(e.t)+.14*y+a*k;return s<37||s>g+f-1?G:W`<rect class="bar" x=${s} y=${x(e.v)} width=${Math.max(k-1,1)} height=${Math.max(110-x(e.v),1)} rx=${Math.min(k/3,3)} fill=${t.colour}>
                  <title>${this._formatTime(e.t,"24h"===i?"24h":"1y")}: ${Et(p,e.v,r)}${o}</title>
                </rect>`}))}
          ${_.every(t=>t.v<=0)?W`<text class="axis" x=${g+f/2} y=${59} text-anchor="middle">${Mt(p,"no_data")}</text>`:G}
        </svg>
      </div>
    </div>`}_amount(t,e,s){return" mL"===s&&t>=1e4?`${Et(this.hass,t/1e3,1)} L`:`${Et(this.hass,t,e)}${s}`}_consumptionPanel(t){const e=this.hass,s=Rt[t.range];return this._barsPanel(Mt(e,"consumption"),t.barSpan,s.barMs,t.range,[{points:t.acidUse,colour:"var(--pw-acid)",label:Mt(e,"acid")},{points:t.chlorineUse,colour:"var(--pw-chlorine)",label:Mt(e,"chlorine")}]," mL",0,this._show("show_filtration"))}_filtrationPanel(t){const e=this.hass,s=Rt[t.range];return this._barsPanel(Mt(e,"filtration_hours"),t.filtrationSpan,"week"===s.filtration?7*zt:zt,"24h"===t.range?"7d":t.range,[{points:t.filtration,colour:"var(--pw-accent)",label:Mt(e,"average")}]," h",1,this._show("show_consumption"),!0)}}Dt.properties={...vt.properties,_range:{state:!0},_data:{state:!0},_hover:{state:!0},_width:{state:!0},_busy:{state:!0}},Dt.styles=[Pt,o`
      .ranges {
        display: inline-flex;
        padding: 3px;
        border-radius: 999px;
        background: var(--pw-panel);
        border: 1px solid var(--pw-panel-border);
        flex: none;
      }
      .ranges.busy {
        opacity: 0.7;
      }
      .ranges button {
        border: 0;
        background: none;
        color: var(--pw-muted);
        font: inherit;
        font-size: 12px;
        font-weight: 650;
        padding: 5px 12px;
        border-radius: 999px;
        cursor: pointer;
        white-space: nowrap;
      }
      .ranges button.selected {
        color: #04121f;
        background: var(--pw-accent);
        box-shadow: 0 0 14px color-mix(in srgb, var(--pw-accent) 50%, transparent);
      }
      :host([theme="auto"]) .ranges button.selected {
        color: var(--text-primary-color, #fff);
        box-shadow: none;
      }
      .chart {
        margin-bottom: 12px;
        padding: 10px 12px 8px;
      }
      .bars-row {
        display: grid;
        grid-template-columns: 1fr;
        gap: 0 12px;
      }
      @container (min-width: 560px) {
        .bars-row {
          grid-template-columns: repeat(auto-fit, minmax(0, 1fr));
        }
      }
      .bars-row .chart:last-child,
      .bars-row .chart {
        margin-bottom: 0;
      }
      @container (max-width: 559px) {
        .bars-row .chart:first-child:not(:last-child) {
          margin-bottom: 12px;
        }
      }
      .chart-head {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 4px 12px;
        flex-wrap: wrap;
        margin-bottom: 4px;
      }
      .chart-legend {
        display: inline-flex;
        flex-wrap: wrap;
        gap: 2px 12px;
        font-size: 11.5px;
        color: var(--pw-muted);
      }
      .chart-legend span,
      .tip span {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        white-space: nowrap;
      }
      .chart-legend b {
        color: var(--pw-text);
        font-weight: 650;
      }
      .key {
        width: 10px;
        height: 3px;
        border-radius: 2px;
        display: inline-block;
        flex: none;
      }
      .band-key {
        height: 8px;
        background: var(--pw-ok);
        opacity: 0.35;
      }
      .pump-key {
        height: 8px;
        background: var(--pw-accent);
        opacity: 0.22;
      }
      .dose-key {
        width: 0;
        height: 0;
        border-radius: 0;
        border-left: 5px solid transparent;
        border-right: 5px solid transparent;
        border-bottom: 8px solid var(--pw-acid);
        background: none !important;
      }
      .dose-key.chlorine {
        border-bottom-color: var(--pw-chlorine);
      }
      .chart-body {
        position: relative;
        touch-action: pan-y;
      }
      svg {
        display: block;
        max-width: 100%;
      }
      .axis {
        fill: var(--pw-muted);
        font-size: 10px;
        font-variant-numeric: tabular-nums;
      }
      .grid-line {
        stroke: var(--pw-faint);
        stroke-width: 1;
        opacity: 0.7;
      }
      .grid-line.x {
        stroke-dasharray: 2 4;
        opacity: 0.5;
      }
      .ideal {
        fill: var(--pw-ok);
        opacity: 0.13;
      }
      .target {
        stroke: var(--pw-ok);
        stroke-width: 1;
        stroke-dasharray: 5 4;
        opacity: 0.7;
      }
      .pump-stripe {
        fill: var(--pw-accent);
        opacity: 0.09;
      }
      .line {
        fill: none;
        stroke-width: 1.8;
        stroke-linejoin: round;
        stroke-linecap: round;
      }
      .envelope {
        opacity: 0.14;
      }
      .dose-mark {
        fill: var(--pw-acid);
      }
      .dose-mark.chlorine {
        fill: var(--pw-chlorine);
      }
      .dose-line {
        stroke: var(--pw-acid);
        stroke-width: 1;
        stroke-dasharray: 1 4;
        opacity: 0.55;
      }
      .dose-line.chlorine {
        stroke: var(--pw-chlorine);
      }
      .bar {
        opacity: 0.9;
      }
      .cross {
        stroke: var(--pw-text);
        stroke-width: 1;
        opacity: 0.5;
        pointer-events: none;
      }
      .cross-dot {
        fill: var(--pw-text);
        stroke-width: 2;
        pointer-events: none;
      }
      .tip {
        position: absolute;
        top: 4px;
        transform: translateX(10px);
        display: flex;
        flex-direction: column;
        gap: 2px;
        padding: 6px 9px;
        border-radius: 10px;
        font-size: 11.5px;
        pointer-events: none;
        white-space: nowrap;
        color: var(--pw-text);
        background: rgba(6, 18, 32, 0.88);
        border: 1px solid var(--pw-panel-border);
        z-index: 1;
      }
      :host([theme="auto"]) .tip {
        background: var(--card-background-color, #fff);
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.18);
      }
      .tip.left {
        transform: translateX(calc(-100% - 10px));
      }
      .tip b {
        font-weight: 650;
      }
    `];const Lt=["show_pool","show_gauges","show_sparklines","show_timeline","show_bottles","show_probes","show_explanation"],Nt=["show_ph","show_orp","show_temperature","show_consumption","show_filtration"],Bt=["24h","7d","30d","1y"];class jt extends lt{constructor(){super(...arguments),this._config={},this._asked=!1}setConfig(t){this._config={...t}}willUpdate(){var t;this.hass&&!this._asked&&(this._asked=!0,(t=this.hass,t.callWS({type:"poolwise/entries"})).then(t=>this._entries=t).catch(()=>this._entries=[]))}_set(t,e){const s={...this._config};""===e||null==e?delete s[t]:s[t]=e,t.startsWith("show_")&&!0===e&&delete s[t],this._config=s,this.dispatchEvent(new CustomEvent("config-changed",{detail:{config:s},bubbles:!0,composed:!0}))}_entrySelector(){const t=this.hass,e=Mt(t,"ed_entry");if(customElements.get("ha-selector"))return I`<ha-selector
        .hass=${t}
        .selector=${{config_entry:{integration:"poolwise"}}}
        .value=${this._config.entry_id}
        .label=${e}
        .required=${!1}
        @value-changed=${t=>{t.stopPropagation(),this._set("entry_id",t.detail.value)}}
      ></ha-selector>`;const s=this._entries||[];return I`<label class="field">
      <span>${e}</span>
      <select
        @change=${t=>this._set("entry_id",t.target.value)}
      >
        <option value="" ?selected=${!this._config.entry_id}>
          ${1===s.length?`${s[0].title} ${Mt(t,"ed_only_entry")}`:"—"}
        </option>
        ${s.map(t=>I`<option value=${t.entry_id} ?selected=${t.entry_id===this._config.entry_id}>
              ${t.title}
            </option>`)}
      </select>
    </label>`}render(){const t=this.hass;if(!t)return I``;const e=this._config;return I`<div class="form">
      ${this._entrySelector()}
      <label class="field">
        <span>${Mt(t,"ed_title")}</span>
        <input
          type="text"
          .value=${e.title||""}
          @change=${t=>this._set("title",t.target.value.trim())}
        />
      </label>
      <label class="field">
        <span>${Mt(t,"ed_theme")}</span>
        <select @change=${t=>this._set("theme",t.target.value)}>
          <option value="glass" ?selected=${"auto"!==e.theme}>${Mt(t,"ed_theme_glass")}</option>
          <option value="auto" ?selected=${"auto"===e.theme}>${Mt(t,"ed_theme_auto")}</option>
        </select>
      </label>
      ${this.withRange?I`<label class="field">
            <span>${Mt(t,"ed_range")}</span>
            <select @change=${t=>this._set("range",t.target.value)}>
              ${Bt.map(s=>I`<option value=${s} ?selected=${(e.range||"24h")===s}>
                    ${Mt(t,`range_${s}`)}
                  </option>`)}
            </select>
          </label>`:G}
      <fieldset>
        <legend>${Mt(t,"ed_sections")}</legend>
        ${this.sections.map(s=>I`<label class="check">
              <input
                type="checkbox"
                .checked=${!1!==e[s]}
                @change=${t=>this._set(s,t.target.checked)}
              />
              <span>${Mt(t,`ed_${s}`)}</span>
            </label>`)}
      </fieldset>
    </div>`}}jt.properties={hass:{attribute:!1},_config:{state:!0},_entries:{state:!0}},jt.styles=o`
    .form {
      display: flex;
      flex-direction: column;
      gap: 16px;
      color: var(--primary-text-color);
    }
    .field {
      display: flex;
      flex-direction: column;
      gap: 6px;
      font-size: 13px;
    }
    .field > span,
    legend {
      color: var(--secondary-text-color);
      font-size: 12px;
    }
    input[type="text"],
    select {
      font: inherit;
      font-size: 14px;
      color: var(--primary-text-color);
      background: var(--input-fill-color, var(--secondary-background-color, transparent));
      border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.4));
      border-radius: 8px;
      padding: 10px 12px;
      min-height: 42px;
      box-sizing: border-box;
    }
    input[type="text"]:focus,
    select:focus {
      outline: 2px solid var(--primary-color);
      outline-offset: -1px;
    }
    fieldset {
      border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.4));
      border-radius: 8px;
      margin: 0;
      padding: 8px 12px 12px;
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(190px, 1fr));
      gap: 6px 12px;
    }
    .check {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 14px;
      min-height: 32px;
      cursor: pointer;
    }
    .check input {
      width: 18px;
      height: 18px;
      accent-color: var(--primary-color);
    }
  `;const Ft=36e5,It=new Set(["dosing","dose_requested"]);function Wt(t,e,s){let i=`M0 ${t}`;for(let t=0;t<800;t+=s)i+=` q ${s/4} ${-e} ${s/2} 0 t ${s/2} 0`;return`${i} V 170 H 0 Z`}const qt=[Wt(44,7,200),Wt(50,5,160),Wt(56,4,100)];function Gt(t,e,s,i){const a=i*Math.PI/180;return[t+s*Math.cos(a),e+s*Math.sin(a)]}function Vt(t,e,s,i,a){const[o,r]=Gt(t,e,s,i),[n,l]=Gt(t,e,s,a),p=a-i>180?1:0;return`M ${o.toFixed(2)} ${r.toFixed(2)} A ${s} ${s} 0 ${p} 1 ${n.toFixed(2)} ${l.toFixed(2)}`}class Xt extends vt{constructor(){super(...arguments),this._history={at:0,ph:[],orp:[],pump:[]},this._visible=!0,this._fetching=!1}static getConfigElement(){return document.createElement("poolwise-card-editor")}static getStubConfig(){return{theme:"glass"}}setConfig(t){if(!t)throw new Error("Invalid configuration");this._config={...t}}getCardSize(){return 9}getGridOptions(){return{columns:12,min_columns:4,rows:"auto",min_rows:4}}connectedCallback(){super.connectedCallback(),this._timer=window.setInterval(()=>{this._maybeFetchHistory(),this._visible&&this.requestUpdate()},6e4),"IntersectionObserver"in window&&(this._observer=new IntersectionObserver(t=>{this._visible=t.some(t=>t.isIntersecting)}),this._observer.observe(this))}disconnectedCallback(){super.disconnectedCallback(),window.clearInterval(this._timer),this._observer?.disconnect()}poolReady(){this._history={at:0,ph:[],orp:[],pump:[]},this._maybeFetchHistory()}_show(t){return!1!==this._config?.[t]}_maybeFetchHistory(){if(!this.hass||!this._pool||this._fetching)return;const t=Date.now();if(t-this._history.at<3e5)return;const e=this._pool,s=e.entities.ph,i=e.entities.orp,a=e.entities.pump_running,o=new Date(t-24*Ft);this._fetching=!0,gt(this.hass,[s,i,a],o,new Date(t)).then(e=>{const r={start:o.getTime(),end:t};this._history={at:t,ph:_t(ft(e[s]),r,144),orp:_t(ft(e[i]),r,144),pump:mt(e[a],t)}}).catch(()=>{this._history={...this._history,at:t}}).finally(()=>{this._fetching=!1})}render(){if(!this._config||!this.hass)return I``;if(!this._pool)return I`<ha-card>
        <div class="message">
          ${this._failed?I`<b>${Mt(this.hass,"error")}</b>${Mt(this.hass,"error_hint")}`:Mt(this.hass,"loading")}
        </div>
      </ha-card>`;const t=this._show("show_gauges");return I`<ha-card class=${this._visible?"":"paused"}>
      ${this._renderHeader()}
      <div class="layout">
        ${this._show("show_pool")?this._renderPool():G}
        ${t?I`<div class="gauges">
              ${this._renderGauge("ph","acid")}${this._renderGauge("orp","chlorine")}
            </div>`:G}
        ${this._show("show_timeline")?this._renderTimeline():G}
        ${this._show("show_bottles")?this._renderBottles():G}
        ${this._show("show_probes")?this._renderProbes():G}
        ${this._show("show_explanation")?this._renderExplanation():G}
      </div>
    </ha-card>`}_renderHeader(){const t=this.hass,e=this.entity("filtration_status"),s="boost"===e?.state?"warn":"running"===e?.state?"accent":"pending"===e?.state?"":"ok";return I`<div class="header">
      <svg class="logo" viewBox="0 0 24 24" aria-hidden="true">
        <path
          d="M2 16c1.7 0 1.7 1.5 3.3 1.5S7 16 8.700 16s1.700 1.500 3.300 1.500S13.700 16 15.300 16s1.700 1.500 3.400 1.500S20.300 16 22 16M2 20c1.700 0 1.700 1.500 3.300 1.500S7 20 8.700 20s1.700 1.500 3.300 1.500 1.700-1.500 3.300-1.500 1.700 1.500 3.400 1.500S20.300 20 22 20"
        />
        <path d="M12 3c2.600 3 4 5 4 7a4 4 0 0 1-8 0c0-2 1.400-4 4-7z" />
      </svg>
      <div class="title">${this._config?.title||this._pool?.title||"PoolWise"}</div>
      ${this.on("interlock_alarm")?I`<span class="chip bad"><span class="dot"></span>${Mt(t,"interlock")}</span>`:G}
      ${this.on("urgency")?I`<span class="chip warn"><span class="dot"></span>${Mt(t,"urgency")}</span>`:G}
      ${e?I`<span class="chip ${s}"
            ><span class="dot"></span>${this.stateText("filtration_status")}</span
          >`:G}
    </div>`}_dosing(t){const e=this.entity(`${t}_status`)?.state;if(e&&It.has(e))return!0;const s="acid"===t?this._pool?.sources.acid_pump_state:this._pool?.sources.chlorine_pump_state;return!0===ut(this.hass,s)}_renderPool(){const t=this.hass,e=this._pool,s=this.value("water_temperature"),i=!0===this.entity("water_temperature")?.attributes.stale,a=ct(t,e.sources.air_temperature),o=this.on("pump_running"),r=this._dosing("acid"),n=this._dosing("chlorine"),[l,p,d]=function(t){const e=t??24,s=Math.min(Math.max((e-12)/20,0),1),i=214-44*s;return[`hsl(${i} 92% ${62+6*s}%)`,`hsl(${i+4} 88% ${42+6*s}%)`,`hsl(${i+10} 85% ${20+6*s}%)`]}(s),h=!0===this.on("boost_active"),c=this.entity("boost_end")?.state,u=this.value("boost_duration");let g="";if(h&&c){const t=Math.max(0,Math.round((Date.parse(c)-Date.now())/6e4));g=t>=60?`${Math.floor(t/60)} h ${String(t%60).padStart(2,"0")} min`:`${t} min`}const f=Mt(t,!0===o?"pump_on":!1===o?"pump_off":"pump_unknown");return I`<div
      class="pool ${o?"running":""}"
      style="--pw-water-light:${l};--pw-water-mid:${p};--pw-water-deep:${d}"
    >
      <svg class="water" viewBox="0 0 400 170" preserveAspectRatio="xMaxYMid slice" aria-hidden="true">
        <defs>
          <linearGradient id="pw-depth" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color="var(--pw-water-mid)" />
            <stop offset="1" stop-color="var(--pw-water-deep)" />
          </linearGradient>
          <linearGradient id="pw-sky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color="var(--pw-water-light)" stop-opacity="0.05" />
            <stop offset="1" stop-color="var(--pw-water-light)" stop-opacity="0.22" />
          </linearGradient>
          <radialGradient id="pw-glint" cx="0.5" cy="0.5" r="0.5">
            <stop offset="0" stop-color="#fff" stop-opacity="0.55" />
            <stop offset="1" stop-color="#fff" stop-opacity="0" />
          </radialGradient>
        </defs>
        <rect width="400" height="170" fill="url(#pw-sky)" />
        <g class="wave w1"><path d=${qt[0]} fill="var(--pw-water-light)" opacity="0.35" /></g>
        <g class="wave w2"><path d=${qt[1]} fill="var(--pw-water-mid)" opacity="0.7" /></g>
        <g class="wave w3"><path d=${qt[2]} fill="url(#pw-depth)" /></g>
        <g class="caustics">
          <ellipse cx="90" cy="118" rx="60" ry="7" fill="url(#pw-glint)" opacity="0.5" />
          <ellipse cx="250" cy="140" rx="80" ry="8" fill="url(#pw-glint)" opacity="0.35" />
          <ellipse cx="340" cy="104" rx="46" ry="5" fill="url(#pw-glint)" opacity="0.4" />
        </g>
        <g class="jet">
          <rect x="390" y="88" width="14" height="14" rx="4" fill="rgba(255,255,255,0.75)" />
          <rect x="386" y="91" width="6" height="8" rx="2" fill="rgba(255,255,255,0.9)" />
          ${[0,1,2].map(t=>W`<rect class="streak s${t}" x="344" y=${90+4.5*t} width="38" height="1.600" rx="0.800" fill="#fff" />`)}
        </g>
        ${r?this._bubbles("acid",374):G}
        ${n?this._bubbles("chlorine",352):G}
      </svg>
      <div class="pool-overlay">
        <div class="temps">
          <div class="water-temp">
            <span class="big">${Et(t,s,1)}</span><span class="unit">°C</span>
          </div>
          <div class="sub">
            ${Mt(t,"water")}${i?I` · <span class="warn-text">${Mt(t,"stale")}</span>`:G}
            ${null!==a?I`<span class="sep">·</span>${Mt(t,"air")} ${Et(t,a,1)} °C`:G}
          </div>
        </div>
        <div class="pool-actions">
          <span class="chip ${o?"accent":""} pump-chip">
            <svg class="fan ${o?"spin":""}" viewBox="0 0 24 24" aria-hidden="true">
              <path
                d="M12 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2zm.500-9c4.500 0 4.600 3.600 2.200 4.800-1 .500-1.400 1.600-1.600 2.500.400.200.800.500 1.100.900 3.700-2 7.700-1.200 7.700 2.300 0 4.500-3.600 4.600-4.800 2.200-.500-1-1.600-1.400-2.500-1.600-.200.400-.500.800-.900 1.100 2 3.700 1.200 7.700-2.300 7.700-4.500 0-4.600-3.600-2.200-4.800 1-.500 1.400-1.600 1.600-2.500-.400-.200-.800-.500-1.100-.900-3.700 2-7.700 1.200-7.700-2.300 0-4.500 3.600-4.600 4.800-2.200.500 1 1.600 1.400 2.500 1.600.200-.400.500-.800.900-1.100-2-3.700-1.200-7.700 2.300-7.700z"
              />
            </svg>
            ${f}
          </span>
          ${r?I`<span class="chip dose acid"><span class="dot"></span>${Mt(t,"acid")}</span>`:G}
          ${n?I`<span class="chip dose chlorine"><span class="dot"></span>${Mt(t,"chlorine")}</span>`:G}
          <button
            class="boost ${h?"active":""}"
            @click=${this._toggleBoost}
            ?disabled=${!this.eid(h?"cancel_boost":"boost")}
          >
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M13 2 4.500 13.500H11L10 22l8.500-11.500H12L13 2z" />
            </svg>
            <span>
              ${h?Mt(t,"boost_cancel"):null!==u?Mt(t,"boost_start",{hours:Et(t,u,u%1?1:0)}):Mt(t,"boost")}
              ${h&&g?I`<small>${Mt(t,"boost_left",{time:g})}</small>`:G}
            </span>
          </button>
        </div>
      </div>
    </div>`}_bubbles(t,e){return W`<g class="bubbles ${t}">
      ${[0,1,2,3,4,5,6].map(t=>W`<circle class="bubble b${t}" cx=${e+7*t%16-8} cy="104" r=${1.6+t%3*.9} />`)}
    </g>`}_toggleBoost(){if(!this.hass)return;const t=!0===this.on("boost_active"),e=this.eid(t?"cancel_boost":"boost");e&&this.hass.callService("button","press",{entity_id:e})}_renderGauge(t,e){const s=this.hass,i=this._pool?.settings[t],a=this.entity(t),o=this.value(t),r="ph"===t?2:0,n=!1!==a?.attributes.valid_now,l="ph"===t?this._history.ph:this._history.orp,p=60,d=58;let h=G,c=G,u=G,g="none";if(i){const t=.08*(i.alarm_high-i.alarm_low),e=i.alarm_low-t,s=i.alarm_high+t,a=t=>150+240*Math.min(Math.max((t-e)/(s-e),0),1);h=W`<path class="band" d=${Vt(p,d,46,a(i.band_low),a(i.band_high))} />`;const[r,n]=Gt(p,d,38,a(i.setpoint)),[l,f]=Gt(p,d,54,a(i.setpoint));if(u=W`<line class="setpoint" x1=${r} y1=${n} x2=${l} y2=${f} />`,null!==o){g=o<i.alarm_low||o>i.alarm_high?"bad":o<i.band_low||o>i.band_high?"warn":"ok";const[t,e]=Gt(p,d,46,a(o));c=W`<circle class="marker-glow" cx=${t} cy=${e} r="9" /><circle class="marker" cx=${t} cy=${e} r="5" />`}}let f=G;if(null!==o&&l.length>1){const e=function(t,e){let s=null;for(const i of t){if(i.t>e)break;s=i}return s}(l,Date.now()-Ft);if(e){const i=o-e.v,a="ph"===t?.03:5;f=I`<span class="trend" title="1 h">
          <svg viewBox="0 0 24 24" style="transform:rotate(${i>a?-40:i<-a?40:0}deg)" aria-hidden="true">
            <path d="M4 12h14m-5-6 6 6-6 6" />
          </svg>
          ${i>0?"+":i<0?"−":"±"}${Et(s,Math.abs(i),r)}
        </span>`}}const m=this.stateText(`${e}_status`),_=!0===this.on(`${e}_blocked`),b=!0===this.on(`${t}_alarm`);return I`<div class="panel gauge ${g} ${n?"":"invalid"}">
      <div class="gauge-top">
        <span class="label">${Mt(s,t)}</span>
        ${f}
      </div>
      <svg class="dial" viewBox="0 0 120 92" aria-hidden="true">
        <path class="track" d=${Vt(p,d,46,150,390)} />
        ${h}${u}${c}
        <text class="reading" x=${p} y=${64} text-anchor="middle">${Et(s,o,r)}</text>
        <text class="reading-unit" x=${p} y=${80} text-anchor="middle">
          ${"orp"===t?"mV":i?`${Mt(s,"setpoint")} ${Et(s,i.setpoint,1)}`:""}
        </text>
      </svg>
      ${this._show("show_sparklines")?this._renderSparkline(l,i):G}
      <div class="gauge-status ${_||b?"bad-text":""}">
        <span class="swatch ${e}"></span>
        <span class="ellipsis">${Mt(s,e)}: ${_?Mt(s,"blocked"):m??"—"}</span>
      </div>
    </div>`}_renderSparkline(t,e){const s=200,i=34;if(t.length<2)return I`<svg class="spark" viewBox="0 0 ${s} ${i}" preserveAspectRatio="none"></svg>`;const a=Date.now(),o=a-24*Ft;let r=Math.min(...t.map(t=>t.v)),n=Math.max(...t.map(t=>t.v));e&&(r=Math.min(r,e.band_low),n=Math.max(n,e.band_high));const l=.12*(n-r)||1;r-=l,n+=l;const p=t=>(t-o)/(a-o)*s,d=t=>i-(t-r)/(n-r)*i,h=t.map((t,e)=>`${e?"L":"M"}${p(t.t).toFixed(1)} ${d(t.v).toFixed(1)}`).join(" "),c=`${h} L${p(t[t.length-1].t).toFixed(1)} 34 L${p(t[0].t).toFixed(1)} 34 Z`;return I`<svg class="spark" viewBox="0 0 ${s} ${i}" preserveAspectRatio="none" aria-hidden="true">
      ${e?W`<rect class="spark-band" x="0" width=${s} y=${d(e.band_high)} height=${Math.max(d(e.band_low)-d(e.band_high),0)} />`:G}
      <path class="spark-area" d=${c} />
      <path class="spark-line" d=${h} />
    </svg>`}_planSlots(){const t=ht(this.hass,this._pool?.sources.plan)?.attributes.plan;if(!Array.isArray(t))return[];const e=[];for(const s of t){const t=Date.parse(s?.start),i=Number(s?.hours);!Number.isFinite(t)||!Number.isFinite(i)||i<=0||e.push({start:t,end:t+i*Ft,grid:!0===s.grid})}return e}_renderTimeline(){const t=this.hass,e=this._pool,s=Date.now(),i=$t(e.settings.day_start,0),a=function(t,e){const s=new Date(t-36e5*e);return s.setHours(0,0,0,0),s.getTime()+36e5*e}(s,i),o=a+24*Ft,r=t=>Math.min(Math.max((t-a)/(o-a)*100,0),100),n=this.value("filtered_hours_today"),l=this.value("guaranteed_hours"),p=this.value("maximum_hours"),d=this.entity("filtration_deadline")?.state;let h=d?Date.parse(d):NaN;Number.isFinite(h)||(h=a+($t(e.settings.deadline,17)-i+24)%24*Ft);const c=!0===this.on("pump_running"),u=this._history.pump.map(t=>({start:Math.max(t.start,a),end:Math.min(t.end>=this._history.at&&c?s:t.end,s)})).filter(t=>t.end>t.start),g=this._planSlots().filter(t=>t.end>s&&t.start<o),f=Math.max((l??0)-(n??0),0);let m=null;if(!g.length&&f>.05){const t=Math.max(s,Math.min(h,o)-f*Ft);m={start:t,end:Math.min(t+f*Ft,o)}}const _=(t,e)=>W`<rect class=${e} x=${10*r(t.start)} y="0" width=${Math.max(10*(r(t.end)-r(t.start)),1.5)} height="30" rx="2" />`,b=g.some(t=>!t.grid),w=g.some(t=>t.grid);return I`<div class="panel timeline">
      <div class="row-head">
        <span class="label">${Mt(t,"filtration")}</span>
        <span class="hours">
          <b>${Mt(t,"hours_of",{done:Et(t,n,1),target:Et(t,l,1)})}</b>
          ${null!==p?I`<span class="muted"> · ${Mt(t,"hours_max",{max:Et(t,p,1)})}</span>`:G}
        </span>
      </div>
      <div class="bar-wrap">
        <svg class="bar" viewBox="0 0 1000 30" preserveAspectRatio="none" aria-hidden="true">
          <defs>
            <pattern id="pw-hatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <rect width="4" height="8" fill="currentColor" />
            </pattern>
          </defs>
          <rect class="bar-track" x="0" y="0" width="1000" height="30" rx="6" />
          ${g.map(t=>_(t,t.grid?"slot grid":"slot solar"))}
          ${m?_(m,"slot pending"):G}
          ${u.map(t=>_(t,"slot done"))}
        </svg>
        ${h>=a&&h<=o?I`<div class="mark deadline" style="left:${r(h)}%" title=${Mt(t,"deadline")}>
              <span></span>
            </div>`:G}
        <div class="mark now" style="left:${r(s)}%"><span></span></div>
      </div>
      <div class="ticks">
        ${[0,6,12,18,24].map(t=>{const e=(Math.round(i)+t)%24;return I`<span style="left:${t/24*100}%">${String(e).padStart(2,"0")}</span>`})}
      </div>
      <div class="legend">
        <span><i class="key done"></i>${Mt(t,"done")}</span>
        ${b?I`<span><i class="key solar"></i>${Mt(t,"solar")}</span>`:G}
        ${w?I`<span><i class="key grid"></i>${Mt(t,"grid")}</span>`:G}
        ${m?I`<span><i class="key pending"></i>${Mt(t,"pending")}</span>`:G}
        <span><i class="key deadline"></i>${Mt(t,"deadline")}
          ${new Date(h).toLocaleTimeString([],{hour:"2-digit",minute:"2-digit"})}</span>
      </div>
    </div>`}_renderBottles(){return I`<div class="bottles">
      ${this._renderBottle("acid")}${this._renderBottle("chlorine")}
    </div>`}_renderBottle(t){const e=this.hass,s=this.value(`${t}_remaining_percent`),i=this.value(`${t}_remaining`),a=this.value(`${t}_days_remaining`),o=!0===this.on(`${t}_bottle_low`),r=null!==s&&s<=0,n=Math.min(Math.max(s??0,0),100)/100*40,l=this.value(`${t}_dosed_today`);return I`<div class="panel bottle ${t} ${o?"low":""}">
      <svg viewBox="0 0 34 56" aria-hidden="true">
        <defs>
          <clipPath id="pw-bottle-${t}">
            <path d="M11 2h12v6l5 6v34a4 4 0 0 1-4 4H10a4 4 0 0 1-4-4V14l5-6z" />
          </clipPath>
        </defs>
        <g clip-path="url(#pw-bottle-${t})">
          <rect class="bottle-bg" x="0" y="0" width="34" height="56" />
          <rect class="bottle-fill" x="0" y=${52-n} width="34" height=${n+4} />
        </g>
        <path class="bottle-outline" d="M11 2h12v6l5 6v34a4 4 0 0 1-4 4H10a4 4 0 0 1-4-4V14l5-6z" />
      </svg>
      <div class="bottle-text">
        <span class="label">${Mt(e,t)}</span>
        <span class="bottle-level">
          ${Et(e,s,0)}<small> %</small>
          ${o?I`<span class="chip ${r?"bad":"warn"} tiny">${Mt(e,r?"empty":"low")}</span>`:G}
        </span>
        <span class="muted small">
          ${null!==i?I`${Et(e,i/1e3,1)} L`:"—"}
          ${null!==a?I` · ${Mt(e,"days_left",{days:Et(e,a,0)})}`:G}
        </span>
        ${null!==l&&l>0?I`<span class="muted small">+${Et(e,l,0)} mL</span>`:G}
      </div>
    </div>`}_renderProbes(){const t=this.hass,e=["ph","orp"].filter(t=>this.eid(`${t}_confidence`)||this.eid(`${t}_calibration_due`)),s=this.entity("model_confidence")?.state??null,i="high"===s?"confidence_high":"medium"===s?"confidence_medium":"low"===s?"confidence_low":"learning"===s?"model_learning":null;return e.length||null!==i?I`<div class="panel probes">
      ${e.map(e=>{const s=this.entity(`${e}_confidence`)?.state,i=this.value(`${e}_calibration_due`),a=this.value(`${e}_probe_life`),o="high"===s?"confidence_high":"medium"===s?"confidence_medium":"low"===s?"confidence_low":null;return I`<div class="probe">
          <span class="chip ${"high"===s?"ok":"medium"===s?"warn":"low"===s?"bad":""}"><span class="dot"></span>${Mt(t,"ph"===e?"probe_ph":"probe_orp")}</span>
          <span class="probe-text">
            ${o?Mt(t,o):"—"}
            ${null!==i?I`<span class="muted">
                  ·
                  ${i>=0?Mt(t,"recalibrate_in",{days:Et(t,i,0)}):I`<span class="warn-text">${Mt(t,"recalibrate_overdue",{days:Et(t,-i,0)})}</span>`}
                </span>`:G}
            ${null!==a?I`<span class="muted"> · ${Mt(t,"life_left",{percent:Et(t,a,0)})}</span>`:G}
          </span>
        </div>`})}
      ${null!==i?I`<div class="probe">
            <span class="chip accent"><span class="dot"></span>${Mt(t,"model")}</span>
            <span class="probe-text">${Mt(t,i)}</span>
          </div>`:G}
    </div>`:G}_renderExplanation(){const t=this.entity("explanation");if(!t)return G;const e=String(t.attributes.text||t.state);return I`<div class="explanation">
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 3a9 9 0 0 0-7.800 13.500L3 21l4.700-1.200A9 9 0 1 0 12 3zm-1 5h2v2h-2zm0 4h2v5h-2z" />
      </svg>
      <p>${e}</p>
    </div>`}}Xt.properties={...vt.properties,_history:{state:!0},_visible:{state:!0}},Xt.styles=[Pt,o`
      .logo {
        width: 26px;
        height: 26px;
        flex: none;
        fill: none;
        stroke: var(--pw-accent);
        stroke-width: 1.600;
        stroke-linecap: round;
        stroke-linejoin: round;
        filter: drop-shadow(0 0 6px color-mix(in srgb, var(--pw-accent) 60%, transparent));
      }
      .layout {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 12px;
      }
      .layout > * {
        grid-column: 1 / -1;
      }
      .gauges,
      .bottles {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 12px;
      }

      /* Pool */
      .pool {
        position: relative;
        height: 190px;
        border-radius: 18px;
        overflow: hidden;
        border: 1px solid var(--pw-panel-border);
        background: linear-gradient(180deg, rgba(255, 255, 255, 0.03), rgba(0, 0, 0, 0.12));
        --pw-wave: 15s;
      }
      .pool.running {
        --pw-wave: 5.500s;
      }
      .water {
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        display: block;
      }
      .wave {
        animation: pw-drift var(--pw-wave) linear infinite;
        will-change: transform;
      }
      .wave.w2 {
        animation-duration: calc(var(--pw-wave) * 1.500);
        animation-direction: reverse;
      }
      .wave.w3 {
        animation-duration: calc(var(--pw-wave) * 0.800);
      }
      @keyframes pw-drift {
        from {
          transform: translateX(0);
        }
        to {
          transform: translateX(-400px);
        }
      }
      .caustics {
        animation: pw-shimmer 7s ease-in-out infinite alternate;
        mix-blend-mode: screen;
      }
      @keyframes pw-shimmer {
        from {
          transform: translateX(-14px);
          opacity: 0.55;
        }
        to {
          transform: translateX(14px);
          opacity: 1;
        }
      }
      .jet {
        opacity: 0.5;
      }
      .streak {
        opacity: 0;
      }
      .running .streak {
        animation: pw-streak 1.400s linear infinite;
      }
      .streak.s1 {
        animation-delay: 0.450s;
      }
      .streak.s2 {
        animation-delay: 0.900s;
      }
      @keyframes pw-streak {
        0% {
          transform: translateX(8px);
          opacity: 0;
        }
        30% {
          opacity: 0.7;
        }
        100% {
          transform: translateX(-70px);
          opacity: 0;
        }
      }
      .bubble {
        fill: rgba(255, 255, 255, 0.85);
        stroke-width: 0.800;
        animation: pw-rise 2.600s ease-in infinite;
        transform-box: fill-box;
        transform-origin: center;
        opacity: 0;
      }
      .bubbles.acid .bubble {
        stroke: var(--pw-acid);
        fill: color-mix(in srgb, var(--pw-acid) 45%, #fff);
      }
      .bubbles.chlorine .bubble {
        stroke: var(--pw-chlorine);
        fill: color-mix(in srgb, var(--pw-chlorine) 40%, #fff);
      }
      .b1 {
        animation-delay: 0.350s;
      }
      .b2 {
        animation-delay: 0.750s;
      }
      .b3 {
        animation-delay: 1.100s;
      }
      .b4 {
        animation-delay: 1.500s;
      }
      .b5 {
        animation-delay: 1.900s;
      }
      .b6 {
        animation-delay: 2.250s;
      }
      @keyframes pw-rise {
        0% {
          transform: translate(0, 0) scale(0.6);
          opacity: 0;
        }
        15% {
          opacity: 0.95;
        }
        100% {
          transform: translate(-22px, -50px) scale(1.300);
          opacity: 0;
        }
      }
      .paused .wave,
      .paused .caustics,
      .paused .streak,
      .paused .bubble,
      .paused .spin {
        animation-play-state: paused;
      }
      .pool-overlay {
        position: absolute;
        inset: 0;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        padding: 12px 14px;
        color: #fff;
      }
      .temps {
        text-shadow: 0 2px 14px rgba(0, 20, 40, 0.55);
      }
      :host([theme="auto"]) .temps {
        color: var(--pw-text);
        text-shadow: none;
      }
      .water-temp {
        display: flex;
        align-items: baseline;
        gap: 4px;
        line-height: 1;
      }
      .big {
        font-size: 46px;
        font-weight: 700;
        letter-spacing: -0.02em;
        font-variant-numeric: tabular-nums;
      }
      .unit {
        font-size: 20px;
        font-weight: 500;
        opacity: 0.85;
      }
      .sub {
        margin-top: 4px;
        font-size: 13px;
        font-weight: 500;
        opacity: 0.92;
      }
      .sep {
        margin: 0 6px;
        opacity: 0.6;
      }
      .warn-text {
        color: var(--pw-warn);
      }
      .bad-text {
        color: var(--pw-bad);
      }
      .pool-actions {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
      }
      .pool-actions .chip {
        background: rgba(4, 20, 36, 0.5);
        border-color: rgba(255, 255, 255, 0.16);
        color: #fff;
        -webkit-backdrop-filter: blur(6px);
        backdrop-filter: blur(6px);
      }
      .pool-actions .chip.accent {
        color: #b9f6ff;
      }
      .chip.dose.acid {
        color: var(--pw-acid);
      }
      .chip.dose.chlorine {
        color: var(--pw-chlorine);
      }
      .fan {
        width: 15px;
        height: 15px;
        fill: currentColor;
      }
      .fan.spin {
        animation: pw-spin 1.600s linear infinite;
      }
      @keyframes pw-spin {
        to {
          transform: rotate(360deg);
        }
      }
      .boost {
        margin-left: auto;
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 8px 14px;
        border-radius: 999px;
        border: 1px solid rgba(255, 255, 255, 0.28);
        background: linear-gradient(135deg, rgba(94, 234, 255, 0.3), rgba(59, 130, 246, 0.34));
        color: #fff;
        font: inherit;
        font-size: 13px;
        font-weight: 650;
        cursor: pointer;
        -webkit-backdrop-filter: blur(6px);
        backdrop-filter: blur(6px);
        box-shadow: 0 4px 18px rgba(0, 180, 255, 0.25);
        transition: transform 0.15s ease, box-shadow 0.15s ease;
        text-align: left;
      }
      .boost:hover {
        transform: translateY(-1px);
        box-shadow: 0 6px 22px rgba(0, 200, 255, 0.4);
      }
      .boost:disabled {
        opacity: 0.5;
        cursor: default;
      }
      .boost.active {
        background: linear-gradient(135deg, rgba(251, 191, 36, 0.5), rgba(249, 115, 22, 0.5));
        box-shadow: 0 4px 18px rgba(251, 146, 60, 0.35);
      }
      .boost svg {
        width: 16px;
        height: 16px;
        fill: currentColor;
        flex: none;
      }
      .boost small {
        display: block;
        font-size: 11px;
        font-weight: 500;
        opacity: 0.85;
      }

      /* Gauges */
      .gauge {
        display: flex;
        flex-direction: column;
        gap: 4px;
        --pw-level: var(--pw-muted);
      }
      .gauge.ok {
        --pw-level: var(--pw-ok);
      }
      .gauge.warn {
        --pw-level: var(--pw-warn);
      }
      .gauge.bad {
        --pw-level: var(--pw-bad);
      }
      .gauge-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        min-height: 18px;
      }
      .trend {
        display: inline-flex;
        align-items: center;
        gap: 3px;
        font-size: 12px;
        font-weight: 600;
        color: var(--pw-muted);
        font-variant-numeric: tabular-nums;
      }
      .trend svg {
        width: 14px;
        height: 14px;
        fill: none;
        stroke: var(--pw-level);
        stroke-width: 2.400;
        stroke-linecap: round;
        stroke-linejoin: round;
      }
      .dial {
        width: 100%;
        max-width: 190px;
        align-self: center;
        display: block;
        overflow: visible;
      }
      .track {
        fill: none;
        stroke: var(--pw-faint);
        stroke-width: 7;
        stroke-linecap: round;
      }
      .band {
        fill: none;
        stroke: var(--pw-ok);
        stroke-width: 7;
        stroke-linecap: round;
        opacity: 0.85;
        filter: drop-shadow(0 0 4px color-mix(in srgb, var(--pw-ok) 70%, transparent));
      }
      .setpoint {
        stroke: var(--pw-text);
        stroke-width: 1.800;
        stroke-linecap: round;
        opacity: 0.9;
      }
      .marker {
        fill: #fff;
        stroke: var(--pw-level);
        stroke-width: 2.500;
      }
      .marker-glow {
        fill: var(--pw-level);
        opacity: 0.3;
      }
      .reading {
        fill: var(--pw-text);
        font-size: 25px;
        font-weight: 700;
        font-variant-numeric: tabular-nums;
        letter-spacing: -0.02em;
      }
      .invalid .reading {
        opacity: 0.6;
      }
      .reading-unit {
        fill: var(--pw-muted);
        font-size: 8.500px;
        font-weight: 600;
        letter-spacing: 0.04em;
      }
      .spark {
        width: 100%;
        height: 34px;
        display: block;
      }
      .spark-band {
        fill: var(--pw-ok);
        opacity: 0.12;
      }
      .spark-area {
        fill: var(--pw-accent);
        opacity: 0.1;
      }
      .spark-line {
        fill: none;
        stroke: var(--pw-accent);
        stroke-width: 1.600;
        vector-effect: non-scaling-stroke;
        stroke-linejoin: round;
      }
      .gauge-status {
        display: flex;
        align-items: center;
        gap: 6px;
        font-size: 12px;
        color: var(--pw-muted);
        min-width: 0;
      }
      .ellipsis {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      .swatch {
        width: 8px;
        height: 8px;
        border-radius: 3px;
        flex: none;
      }
      .swatch.acid {
        background: var(--pw-acid);
      }
      .swatch.chlorine {
        background: var(--pw-chlorine);
      }

      /* Timeline */
      .row-head {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        gap: 8px;
        margin-bottom: 10px;
        flex-wrap: wrap;
      }
      .hours {
        font-size: 13px;
        font-variant-numeric: tabular-nums;
      }
      .bar-wrap {
        position: relative;
        height: 30px;
      }
      .bar {
        width: 100%;
        height: 100%;
        display: block;
        border-radius: 8px;
      }
      .bar-track {
        fill: var(--pw-faint);
        opacity: 0.6;
      }
      .slot.done {
        fill: var(--pw-accent);
        filter: drop-shadow(0 0 3px color-mix(in srgb, var(--pw-accent) 60%, transparent));
      }
      .slot.solar {
        fill: var(--pw-solar);
        opacity: 0.75;
      }
      .slot.grid {
        fill: var(--pw-grid);
        opacity: 0.8;
      }
      .slot.pending {
        color: var(--pw-muted);
        fill: url(#pw-hatch);
        opacity: 0.6;
      }
      .mark {
        position: absolute;
        top: -4px;
        bottom: -4px;
        width: 0;
      }
      .mark span {
        position: absolute;
        top: 0;
        bottom: 0;
        left: -1px;
        width: 2px;
        border-radius: 2px;
      }
      .mark.now span {
        background: var(--pw-text);
        box-shadow: 0 0 8px var(--pw-text);
      }
      .mark.now::before {
        content: "";
        position: absolute;
        top: -3px;
        left: -4px;
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: var(--pw-text);
      }
      .mark.deadline span {
        background: repeating-linear-gradient(
          to bottom,
          var(--pw-bad) 0 4px,
          transparent 4px 7px
        );
      }
      .ticks {
        position: relative;
        height: 16px;
        margin-top: 4px;
        font-size: 10px;
        color: var(--pw-muted);
        font-variant-numeric: tabular-nums;
      }
      .ticks span {
        position: absolute;
        transform: translateX(-50%);
      }
      .ticks span:first-child {
        transform: none;
      }
      .ticks span:last-child {
        transform: translateX(-100%);
      }
      .legend {
        display: flex;
        flex-wrap: wrap;
        gap: 4px 14px;
        margin-top: 6px;
        font-size: 11.500px;
        color: var(--pw-muted);
      }
      .legend span {
        display: inline-flex;
        align-items: center;
        gap: 5px;
      }
      .key {
        width: 10px;
        height: 10px;
        border-radius: 3px;
        display: inline-block;
      }
      .key.done {
        background: var(--pw-accent);
      }
      .key.solar {
        background: var(--pw-solar);
      }
      .key.grid {
        background: var(--pw-grid);
      }
      .key.pending {
        background: repeating-linear-gradient(
          45deg,
          var(--pw-muted) 0 2px,
          transparent 2px 4px
        );
      }
      .key.deadline {
        width: 2px;
        background: var(--pw-bad);
      }

      /* Bottles */
      .bottle {
        display: flex;
        align-items: center;
        gap: 12px;
        --pw-product: var(--pw-acid);
      }
      .bottle.chlorine {
        --pw-product: var(--pw-chlorine);
      }
      .bottle svg {
        width: 34px;
        height: 56px;
        flex: none;
      }
      .bottle-bg {
        fill: var(--pw-faint);
        opacity: 0.5;
      }
      .bottle-fill {
        fill: var(--pw-product);
        opacity: 0.85;
        transition: y 0.6s ease, height 0.6s ease;
      }
      .bottle.low .bottle-fill {
        fill: var(--pw-warn);
      }
      .bottle-outline {
        fill: none;
        stroke: color-mix(in srgb, var(--pw-product) 70%, var(--pw-text));
        stroke-width: 1.500;
        stroke-linejoin: round;
      }
      .bottle-text {
        display: flex;
        flex-direction: column;
        gap: 1px;
        min-width: 0;
      }
      .bottle-level {
        font-size: 22px;
        font-weight: 700;
        line-height: 1.150;
        font-variant-numeric: tabular-nums;
        display: flex;
        align-items: center;
        gap: 6px;
        flex-wrap: wrap;
      }
      .bottle-level small {
        font-size: 12px;
        font-weight: 500;
        color: var(--pw-muted);
        margin-left: -3px;
      }
      .small {
        font-size: 12px;
      }
      .chip.tiny {
        padding: 1px 7px;
        font-size: 10.500px;
      }

      /* Probes */
      .probes {
        display: flex;
        flex-direction: column;
        gap: 8px;
      }
      .probe {
        display: flex;
        align-items: center;
        gap: 10px;
        min-width: 0;
        flex-wrap: wrap;
      }
      .probe-text {
        font-size: 12.500px;
        min-width: 0;
      }

      /* Explanation */
      .explanation {
        display: flex;
        gap: 10px;
        align-items: flex-start;
        padding: 12px 14px;
        border-radius: 16px;
        background: linear-gradient(
          135deg,
          color-mix(in srgb, var(--pw-accent) 12%, transparent),
          color-mix(in srgb, var(--pw-accent) 4%, transparent)
        );
        border: 1px solid color-mix(in srgb, var(--pw-accent) 25%, transparent);
      }
      .explanation svg {
        width: 18px;
        height: 18px;
        flex: none;
        margin-top: 1px;
        fill: var(--pw-accent);
      }
      .explanation p {
        margin: 0;
        font-size: 13.500px;
        line-height: 1.450;
      }

      /* Wide: the pool on the left, the rest beside and below it. */
      @container (min-width: 620px) {
        .pool {
          grid-column: 1;
          height: auto;
          min-height: 230px;
        }
        .gauges {
          grid-column: 2;
        }
        .bottles {
          grid-column: 1;
        }
        .probes {
          grid-column: 2;
        }
        .big {
          font-size: 54px;
        }
      }
      @container (max-width: 380px) {
        ha-card {
          padding: 12px;
        }
        .bottles {
          grid-template-columns: 1fr;
        }
        .big {
          font-size: 38px;
        }
        .pool {
          height: 170px;
        }
        .reading {
          font-size: 23px;
        }
        .boost span small {
          display: none;
        }
      }
      @media (prefers-reduced-motion: reduce) {
        .wave,
        .caustics,
        .streak,
        .bubble,
        .spin {
          animation: none !important;
        }
        .bubble {
          opacity: 0.8;
          transform: translate(-10px, -40px);
        }
        .bubble.b1,
        .bubble.b4 {
          transform: translate(-16px, -62px);
        }
        .bubble.b2,
        .bubble.b5 {
          transform: translate(-4px, -22px);
        }
        .boost {
          transition: none;
        }
      }
    `];const Zt=[["poolwise-card",Xt],["poolwise-chart-card",Dt],["poolwise-card-editor",class extends jt{constructor(){super(...arguments),this.sections=Lt,this.withRange=!1}}],["poolwise-chart-card-editor",class extends jt{constructor(){super(...arguments),this.sections=Nt,this.withRange=!0}}]];for(const[t,e]of Zt)customElements.get(t)||customElements.define(t,e);const Jt=window;Jt.customCards=Jt.customCards||[];const Kt=[{type:"poolwise-card",name:"PoolWise",description:"The pool at a glance: water, pH, ORP, filtration plan, bottles and probes.",preview:!0,documentationURL:"https://github.com/horizonteroot/ha-poolwise"},{type:"poolwise-chart-card",name:"PoolWise charts",description:"pH, ORP, temperature, product dosed and filtration hours over time.",preview:!0,documentationURL:"https://github.com/horizonteroot/ha-poolwise"}];for(const t of Kt)Jt.customCards.some(e=>e.type===t.type)||Jt.customCards.push(t);
