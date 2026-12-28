// Drives the reading of the test kit on the demo page: shared by the smoke
// test and the screenshots.

// The photo of the test kit, from the button to the logged reading: draws a
// synthetic kit (white body, two tubes, five strips each, flat colours), gives
// it to the file input as the camera would, touches the photo where each
// mark is asked for, analyses, logs, and then takes a second photo to see
// the marks proposed. ${log}: whether to press Log (a doubtful photo asks
// once more, and that is answered with yes), "ask" to stop at that question,
// or "close" to close the panel with the reading on screen. ${edit}: values typed into the fields first.
export const kitProbe = (log, edit = {}) => `(function () {
  var LOG = ${JSON.stringify(log)};
  var EDIT = ${JSON.stringify(edit)};
  var card = document.querySelector("poolwise-card");
  var root = card.shadowRoot;
  var text = function (node) { return node ? node.textContent.replace(/\\s+/g, " ").trim() : null; };
  var texts = function (scope, selector) { return Array.prototype.map.call(scope.querySelectorAll(selector), text); };
  var wait = function (ms) { return new Promise(function (resolve) { setTimeout(resolve, ms); }); };
  var until = function (test, what) {
    var tries = 0;
    return new Promise(function (resolve, reject) {
      (function again() {
        var found = test();
        if (found) return resolve(found);
        if (++tries > 100) return reject(new Error("timed out waiting for " + what));
        setTimeout(again, 50);
      })();
    });
  };
  var STRIPS = {
    free_chlorine: [[250, 247, 205], [250, 243, 170], [248, 236, 125], [245, 226, 85], [232, 196, 30]],
    ph: [[240, 205, 60], [240, 150, 55], [232, 100, 70], [222, 70, 95], [200, 50, 140]],
  };
  var TUBE_X = { free_chlorine: 0.3, ph: 0.62 };
  var STRIP_X = { free_chlorine: 0.18, ph: 0.74 };
  var STRIP_Y = [0.78, 0.64, 0.5, 0.36, 0.22];
  var mix = function (a, b, share) { return a.map(function (value, i) { return Math.round(value + share * (b[i] - value)); }); };
  // Chlorine between 1.5 and 3.0, nearer 3.0 (2.4); pH halfway between 6.8 and 7.2 (7.0).
  var TUBES = { free_chlorine: mix(STRIPS.free_chlorine[3], STRIPS.free_chlorine[4], 0.6), ph: mix(STRIPS.ph[0], STRIPS.ph[1], 0.5) };
  var rgb = function (c) { return "rgb(" + c.join(",") + ")"; };
  var kitFile = function () {
    var canvas = document.createElement("canvas");
    canvas.width = 800;
    canvas.height = 600;
    var context = canvas.getContext("2d");
    context.fillStyle = "rgb(236,236,236)";
    context.fillRect(0, 0, 800, 600);
    Object.keys(TUBES).forEach(function (key) {
      context.fillStyle = rgb(TUBES[key]);
      context.fillRect(TUBE_X[key] * 799 - 28, 0.5 * 599 - 110, 57, 221);
      STRIP_Y.forEach(function (y, index) {
        context.fillStyle = rgb(STRIPS[key][index]);
        context.fillRect(STRIP_X[key] * 799 - 34, y * 599 - 24, 69, 49);
      });
    });
    return new Promise(function (resolve) {
      canvas.toBlob(function (blob) { resolve(new File([blob], "kit.png", { type: "image/png" })); }, "image/png");
    });
  };
  var kit = function () { return root.querySelector("poolwise-kit-photo"); };
  var inside = function (selector) { return kit() && kit().shadowRoot ? kit().shadowRoot.querySelector(selector) : null; };
  var give = function (file) {
    var input = inside(".picker input");
    var transfer = new DataTransfer();
    transfer.items.add(file);
    input.files = transfer.files;
    input.dispatchEvent(new Event("change", { bubbles: true }));
    return until(function () { return inside(".photo.editable"); }, "the photo to mark");
  };
  var touch = function (point) {
    var photo = inside(".photo.editable");
    var box = photo.getBoundingClientRect();
    photo.dispatchEvent(new MouseEvent("click", {
      bubbles: true,
      clientX: box.left + point[0] * box.width,
      clientY: box.top + point[1] * box.height,
    }));
    return kit().updateComplete;
  };
  var out = {};
  var buttons = root.querySelectorAll(".kit-button");
  out.buttons = buttons.length;
  out.inTask = Boolean(root.querySelector(".tasks .kit-button"));
  out.inProbes = Boolean(root.querySelector(".kit-row .kit-button"));
  out.label = text(buttons[0]);
  if (!buttons.length) return Promise.resolve(JSON.stringify(out));
  buttons[0].click();
  return card.updateComplete
    .then(function () { return until(function () { return inside(".tips"); }, "the tips"); })
    .then(function () {
      out.tips = texts(kit().shadowRoot, ".tips li");
      out.capture = inside(".picker input").getAttribute("capture");
      out.accept = inside(".picker input").getAttribute("accept");
      out.pickers = Array.prototype.map.call(kit().shadowRoot.querySelectorAll(".picker"), function (label) {
        var input = label.querySelector("input");
        return { label: text(label), capture: input.getAttribute("capture"), accept: input.getAttribute("accept") };
      });
      return kitFile();
    })
    .then(give)
    .then(function () {
      out.hint = text(inside(".hint"));
      out.marksBefore = kit().shadowRoot.querySelectorAll(".mark").length;
      out.analyseDisabled = inside(".analyse").disabled;
      // In the order they are asked for: the tube and the two ends of its scale.
      var order = [];
      ["free_chlorine", "ph"].forEach(function (key) {
        order.push([TUBE_X[key], 0.5], [STRIP_X[key], STRIP_Y[0]], [STRIP_X[key], STRIP_Y[4]]);
      });
      return order.reduce(function (chain, point) { return chain.then(function () { return touch(point); }); }, Promise.resolve());
    })
    .then(function () {
      out.marks = kit().shadowRoot.querySelectorAll(".mark").length;
      out.hintAfter = text(inside(".hint"));
      out.analyseReady = !inside(".analyse").disabled;
      inside(".analyse").click();
      return until(function () { return inside(".verdict"); }, "the verdict");
    })
    .then(function () {
      out.readings = texts(kit().shadowRoot, ".reading");
      out.verdict = text(inside(".verdict"));
      out.issues = texts(kit().shadowRoot, ".issues li");
      out.warnings = texts(kit().shadowRoot, ".warnings li");
      out.notes = text(inside(".notes"));
      out.logButton = text(inside(".log"));
      out.fields = Array.prototype.map.call(kit().shadowRoot.querySelectorAll(".field input"), function (input) { return input.value; });
      out.callsBefore = window.poolwiseServiceCalls.length;
      if (!LOG || !inside(".log")) return null;
      if (LOG === "close") {
        inside(".close").click();
        return card.updateComplete.then(function () { out.notice = text(root.querySelector(".notice-text")); });
      }
      Object.keys(EDIT).forEach(function (key) {
        var input = inside(".field." + key + " input");
        input.value = EDIT[key];
        input.dispatchEvent(new Event("input", { bubbles: true }));
      });
      inside(".log").click();
      return kit().updateComplete
        .then(function () {
          if (LOG === "ask") return null;
          if (!inside(".confirm")) return null;
          out.confirm = text(inside(".confirm span"));
          out.callsAtConfirm = window.poolwiseServiceCalls.length;
          var frame = kit().getBoundingClientRect();
          out.kitOver = Array.prototype.filter.call(kit().shadowRoot.querySelectorAll("*"), function (node) {
            var box = node.getBoundingClientRect();
            return box.width && (box.right > frame.right + 0.5 || box.left < frame.left - 0.5);
          }).length;
          out.kitWidth = Math.round(frame.width);
          inside(".sure").click();
          return null;
        })
        .then(function () { return LOG === "ask" ? null : until(function () { return inside(".logged"); }, "the logged reading"); });
    })
    .then(function () {
      out.logged = text(inside(".logged"));
      out.calls = window.poolwiseServiceCalls.map(function (call) { return { name: call.domain + "." + call.service, data: call.data }; });
      if (!inside(".done")) return null;
      inside(".done").click();
      return card.updateComplete;
    })
    .then(function () {
      out.closed = !kit();
      if (!out.closed || LOG === "close" || LOG === "ask") return null;
      // A second photo: the marks of the first one are proposed.
      root.querySelector(".kit-button").click();
      return card.updateComplete
        .then(function () { return until(function () { return inside(".tips"); }, "the tips again"); })
        .then(kitFile)
        .then(give)
        .then(function () {
          out.proposed = kit().shadowRoot.querySelectorAll(".mark").length;
          out.proposedHint = text(inside(".hint"));
          out.proposedFound = text(inside(".found"));
          // Marks of another photo: not analysed until they are checked.
          out.proposedReady = !inside(".analyse").disabled;
          inside(".reviewed-button").click();
          return kit().updateComplete;
        })
        .then(function () { out.reviewedReady = !inside(".analyse").disabled; });
    })
    .then(function () {
      out.kitCalls = window.poolwiseKitCalls.map(function (call) { return call.type.split("/").pop(); });
      return JSON.stringify(out);
    });
})()`;

// The whole flow with a kit that is found in the photo: a large photo with
// a small kit, turned, is cut out around the kit and framed upright; the
// view is zoomed, panned and turned and a touch or a drag still gives the
// right place on the photo; a mark is corrected, the photo analysed and the
// reading logged. ${steps}: what to do, in order, of "view" (the checks of
// the view), "analyse", "pick" (a strip of the comparison by eye), "log",
// "again" (a photo with no kit after that) and "stop" (leave the panel as
// it is, for a screenshot). ${angle}: how the kit is turned in the photo.
export const flowProbe = (steps, angle = 127) => `(function () {
  var STEPS = ${JSON.stringify(steps)};
  var ANGLE = ${JSON.stringify(angle)};
  var has = function (step) { return STEPS.indexOf(step) >= 0; };
  var card = document.querySelector("poolwise-card");
  var root = card.shadowRoot;
  var text = function (node) { return node ? node.textContent.replace(/\\s+/g, " ").trim() : null; };
  var texts = function (scope, selector) { return Array.prototype.map.call(scope.querySelectorAll(selector), text); };
  var wait = function (ms) { return new Promise(function (resolve) { setTimeout(resolve, ms); }); };
  var until = function (test, what) {
    var tries = 0;
    return new Promise(function (resolve, reject) {
      (function again() {
        var found = test();
        if (found) return resolve(found);
        if (++tries > 160) return reject(new Error("timed out waiting for " + what));
        setTimeout(again, 50);
      })();
    });
  };
  // The kit PoolWise knows: its two scales, the tubes lying between them.
  var GEO = {
    free_chlorine: { tube: [1.21, 3.77], strips: [[0.11, 5.6], [1.04, 5.6], [2.02, 5.6], [2.98, 5.6], [3.95, 5.6]] },
    ph: { tube: [1.21, 1.81], strips: [[0, 0], [0.98, 0], [1.91, 0], [2.89, 0], [3.89, 0]] },
  };
  var STRIPS = {
    free_chlorine: [[250, 247, 205], [250, 243, 170], [248, 236, 125], [245, 226, 85], [232, 196, 30]],
    ph: [[240, 205, 60], [240, 150, 55], [232, 100, 70], [222, 70, 95], [200, 50, 140]],
  };
  var CAPS = { free_chlorine: [232, 172, 20], ph: [196, 38, 44] };
  var mix = function (a, b, share) { return a.map(function (value, i) { return Math.round(value + share * (b[i] - value)); }); };
  // Chlorine between 1.5 and 3.0, nearer 3.0 (2.4); pH halfway between 6.8 and 7.2 (7.0).
  var LIQUID = { free_chlorine: mix(STRIPS.free_chlorine[3], STRIPS.free_chlorine[4], 0.6), ph: mix(STRIPS.ph[0], STRIPS.ph[1], 0.5) };
  var rgb = function (c) { return "rgb(" + c.join(",") + ")"; };
  var WIDTH = 3200, HEIGHT = 2400, UNIT = 58, CX = 0.42 * WIDTH, CY = 0.55 * HEIGHT;
  var turn = ANGLE * Math.PI / 180;
  // A place of the kit (y up, its middle at 2; 2.8) on the photo, in pixels.
  var place = function (point) {
    var x = (point[0] - 2) * UNIT, y = -(point[1] - 2.8) * UNIT;
    return [CX + x * Math.cos(turn) - y * Math.sin(turn), CY + x * Math.sin(turn) + y * Math.cos(turn)];
  };
  var truth = function () {
    var positions = {};
    Object.keys(GEO).forEach(function (key) {
      var fraction = function (point) { var at = place(point); return [at[0] / WIDTH, at[1] / HEIGHT]; };
      positions[key] = { tube: fraction(GEO[key].tube), strips: GEO[key].strips.map(fraction) };
    });
    return { positions: positions, strip: 0.77 * UNIT / WIDTH, angle: ANGLE };
  };
  var kitFile = function () {
    var canvas = document.createElement("canvas");
    canvas.width = WIDTH;
    canvas.height = HEIGHT;
    var context = canvas.getContext("2d");
    context.fillStyle = "rgb(206,209,212)";
    context.fillRect(0, 0, WIDTH, HEIGHT);
    // Things on the table, of the colours a kit has too.
    context.fillStyle = "rgb(190,40,50)";
    context.fillRect(200, 200, 260, 180);
    context.fillStyle = "rgb(225,200,40)";
    context.fillRect(2700, 1900, 300, 240);
    context.translate(CX, CY);
    context.rotate(turn);
    context.scale(UNIT, -UNIT);
    context.translate(-2, -2.8);
    context.fillStyle = "rgb(236,236,236)";
    context.fillRect(-0.8, -0.95, 5.6, 7.5);
    Object.keys(GEO).forEach(function (key) {
      GEO[key].strips.forEach(function (strip, index) {
        context.fillStyle = rgb(STRIPS[key][index]);
        context.fillRect(strip[0] - 0.385, strip[1] - 0.5, 0.77, 1);
      });
      var y = GEO[key].tube[1];
      context.fillStyle = rgb(LIQUID[key]);
      context.fillRect(-0.7, y - 0.6, 5, 1.2);
      context.fillStyle = rgb(CAPS[key]);
      context.fillRect(4.3, y - 0.7, 0.48, 1.4);
    });
    return new Promise(function (resolve) {
      canvas.toBlob(function (blob) { resolve(new File([blob], "kit.jpg", { type: "image/jpeg" })); }, "image/jpeg", 0.95);
    });
  };
  var kit = function () { return root.querySelector("poolwise-kit-photo"); };
  var inside = function (selector) { return kit() && kit().shadowRoot ? kit().shadowRoot.querySelector(selector) : null; };
  var all = function (selector) { return Array.prototype.slice.call(kit().shadowRoot.querySelectorAll(selector)); };
  var settle = function () { return kit().updateComplete.then(function () { return kit().updateComplete; }); };
  var give = function (file) {
    var input = inside(".picker input");
    var transfer = new DataTransfer();
    transfer.items.add(file);
    input.files = transfer.files;
    input.dispatchEvent(new Event("change", { bubbles: true }));
    return until(function () { return inside(".photo.editable"); }, "the photo to mark").then(settle);
  };
  // Where the browser draws a point of the photo: its own reading of the
  // transform of the picture, not the arithmetic of the card.
  var matrix = function () { return new DOMMatrix(getComputedStyle(inside(".photo img")).transform); };
  var size = function () { var image = inside(".photo img"); return [parseFloat(image.style.width), parseFloat(image.style.height)]; };
  var screenOf = function (point) {
    var box = inside(".photo").getBoundingClientRect();
    var at = matrix().transformPoint(new DOMPoint(point[0] * size()[0], point[1] * size()[1]));
    return [box.left + at.x, box.top + at.y];
  };
  var photoOf = function (screen) {
    var box = inside(".photo").getBoundingClientRect();
    var at = matrix().inverse().transformPoint(new DOMPoint(screen[0] - box.left, screen[1] - box.top));
    return [at.x / size()[0], at.y / size()[1]];
  };
  var centre = function (node) { var box = node.getBoundingClientRect(); return [box.left + box.width / 2, box.top + box.height / 2]; };
  var apart = function (a, b) { return Math.max(Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1])); };
  var point = function (key) { return kit()._points[key]; };
  var markNode = function (key) { return inside('.mark[data-key="' + key + '"]'); };
  var chip = function (index) {
    var node = all(".chip")[index];
    if (!/\\bactive\\b/.test(node.className)) node.click();
    return settle();
  };
  var fire = function (target, type, at, more) {
    target.dispatchEvent(new PointerEvent(type, Object.assign({
      bubbles: true, composed: true, cancelable: true, pointerId: 7, pointerType: "touch", isPrimary: true,
      clientX: at[0], clientY: at[1],
    }, more || {})));
  };
  // Touch the middle of the view, a little off it, with the chip of the pH
  // tube active: the mark must land on the place of the photo that is there.
  var touched = 0;
  var touchTest = function (name) {
    var box = inside(".photo").getBoundingClientRect();
    touched += 1;
    var screen = [box.left + box.width / 2 + 9 * touched, box.top + box.height / 2 - 6 * touched];
    var wanted = photoOf(screen);
    return chip(3 + 3).then(function () { return wait(360); }).then(function () {
      inside(".photo.editable").dispatchEvent(new MouseEvent("click", { bubbles: true, clientX: screen[0], clientY: screen[1] }));
      return settle();
    }).then(function () {
      out.touch[name] = Number(apart(point("ph:-1"), wanted).toFixed(5));
      out.markAt[name] = Number(apart(centre(markNode("ph:-1")), screen).toFixed(2));
    });
  };
  var out = { touch: {}, markAt: {} };
  window.poolwiseKitTruth = truth();
  root.querySelector(".kit-button").click();
  var chain = card.updateComplete
    .then(function () { return until(function () { return inside(".tips"); }, "the tips"); })
    .then(kitFile)
    .then(give)
    .then(function () {
      var uploads = window.poolwiseKitCalls.filter(function (call) { return /upload$/.test(call.type); });
      out.uploads = uploads.map(function (call) { return { frame: call.frame, replaces: call.replaces }; });
      out.photo = [kit()._photo.width, kit()._photo.height];
      out.stripPx = kit()._photo.located.strip_px;
      out.found = text(inside(".found"));
      out.foundClass = inside(".found").className;
      out.hint = text(inside(".hint"));
      out.marks = all(".mark").length;
      out.zones = all(".zone").length;
      out.analyseReady = !inside(".analyse").disabled;
      // Upright: the pH scale runs up, the chlorine on the left, and the
      // whole kit in sight, filling most of the view.
      var box = inside(".photo").getBoundingClientRect();
      var low = screenOf(point("ph:0")), high = screenOf(point("ph:4"));
      out.up = [Number((high[0] - low[0]).toFixed(1)), Number((high[1] - low[1]).toFixed(1))];
      out.chlorineLeft = screenOf(point("free_chlorine:-1"))[0] < screenOf(point("ph:-1"))[0];
      var keys = Object.keys(kit()._points);
      var ys = keys.map(function (key) { return screenOf(point(key))[1]; });
      var xs = keys.map(function (key) { return screenOf(point(key))[0]; });
      out.inSight = Math.min.apply(null, xs) > box.left + 8 && Math.max.apply(null, xs) < box.right - 8 && Math.min.apply(null, ys) > box.top + 8 && Math.max.apply(null, ys) < box.bottom - 8;
      out.fills = Number(((Math.max.apply(null, ys) - Math.min.apply(null, ys)) / box.height).toFixed(2));
      out.markOff = Number(Math.max.apply(null, keys.map(function (key) { return apart(centre(markNode(key)), screenOf(point(key))); })).toFixed(2));
      // The marks are where the kit was drawn, in the cut-out that was sent.
      var frame = out.uploads[out.uploads.length - 1].frame || [0, 0, 1, 1];
      var real = truth().positions;
      out.truthOff = Number(Math.max.apply(null, ["free_chlorine", "ph"].map(function (key) {
        var into = function (at) { return [(at[0] - frame[0]) / (frame[2] - frame[0]), (at[1] - frame[1]) / (frame[3] - frame[1])]; };
        return Math.max.apply(null, real[key].strips.map(function (at, index) { return apart(into(at), point(key + ":" + index)); }).concat([apart(into(real[key].tube), point(key + ":-1"))]));
      })).toFixed(4));
      out.whole = Boolean(inside(".tool.whole"));
      out.touchAction = { photo: getComputedStyle(inside(".photo")).touchAction, mark: getComputedStyle(markNode("ph:0")).touchAction };
      out.labels = all(".tool").map(function (node) { return node.getAttribute("aria-label") || text(node); });
    });
  if (has("view")) {
    var saved;
    var markSize, zoneSize, zoomBefore;
    chain = chain
      .then(function () { saved = Object.assign({}, kit()._points); return touchTest("framed"); })
      .then(function () {
        markSize = markNode("ph:2").getBoundingClientRect().width;
        zoneSize = parseFloat(inside('.zone[data-key="ph:2"]').style.width);
        zoomBefore = kit()._view.zoom;
        inside(".tool.zoom-in").click();
        return settle();
      })
      .then(function () {
        out.markSize = [markSize, markNode("ph:2").getBoundingClientRect().width];
        out.zoneGrowth = Number((parseFloat(inside('.zone[data-key="ph:2"]').style.width) / zoneSize).toFixed(3));
        out.zoomGrowth = Number((kit()._view.zoom / zoomBefore).toFixed(3));
        out.touchActionZoomed = getComputedStyle(inside(".photo")).touchAction;
        out.panButtons = all(".tools.pan .tool").length;
        inside(".tool.pan-left").click();
        return settle();
      })
      .then(function () { return touchTest("zoomed"); })
      .then(function () { inside(".tool.rotate").click(); return settle(); })
      .then(function () { return touchTest("quarter"); })
      .then(function () {
        var slider = inside(".fine input");
        slider.value = "17";
        slider.dispatchEvent(new Event("input", { bubbles: true }));
        return settle();
      })
      .then(function () { out.fine = text(inside(".fine .degrees")); return touchTest("fine"); })
      .then(function () {
        // The wheel zooms about the pointer: what is under it stays there.
        var box = inside(".photo").getBoundingClientRect();
        var screen = [box.left + box.width * 0.3, box.top + box.height * 0.6];
        var under = photoOf(screen);
        var zoom = kit()._view.zoom;
        inside(".photo").dispatchEvent(new WheelEvent("wheel", { bubbles: true, cancelable: true, deltaY: -120, clientX: screen[0], clientY: screen[1] }));
        return settle().then(function () {
          out.wheel = [kit()._view.zoom > zoom, Number(apart(photoOf(screen), under).toFixed(5))];
          return touchTest("wheel");
        });
      })
      .then(function () {
        // Two fingers that spread: the photo grows about their middle.
        var box = inside(".photo").getBoundingClientRect();
        var a = [box.left + box.width * 0.4, box.top + box.height * 0.5];
        var b = [box.left + box.width * 0.6, box.top + box.height * 0.5];
        var zoom = kit()._view.zoom;
        kit()._view.zoom = 2;
        var photo = inside(".photo");
        fire(photo, "pointerdown", a, { pointerId: 11 });
        fire(photo, "pointerdown", b, { pointerId: 12 });
        fire(photo, "pointermove", [b[0] + 1, b[1]], { pointerId: 12 });
        fire(photo, "pointermove", [b[0] + 41, b[1]], { pointerId: 12 });
        var grown = kit()._view.zoom;
        fire(photo, "pointerup", [b[0] + 41, b[1]], { pointerId: 12 });
        fire(photo, "pointerup", a, { pointerId: 11 });
        out.pinch = Number((grown / 2).toFixed(3));
        out.pinchWanted = Number(((b[0] + 41 - a[0]) / (b[0] + 1 - a[0])).toFixed(3));
        kit()._view.zoom = zoom;
        kit().requestUpdate();
        return settle();
      })
      .then(function () {
        // Drag the mark of the pH tube: it follows the finger, a magnifier
        // shows what is under it, and no other mark moves.
        var others = Object.assign({}, kit()._points);
        var node = markNode("ph:-1");
        var from = centre(node);
        var to = [from[0] + 23, from[1] - 15];
        var wanted = photoOf(to);
        fire(node, "pointerdown", from);
        fire(window, "pointermove", [from[0] + 10, from[1] - 6]);
        fire(window, "pointermove", to);
        return settle().then(function () {
          var loupe = inside(".loupe");
          var box = loupe ? loupe.getBoundingClientRect() : null;
          out.loupe = Boolean(loupe) && !(to[0] >= box.left && to[0] <= box.right && to[1] >= box.top && to[1] <= box.bottom);
          out.loupeSize = box ? Math.round(box.width) : 0;
          fire(window, "pointerup", to);
          return settle();
        }).then(function () {
          out.drag = Number(apart(point("ph:-1"), wanted).toFixed(5));
          out.loupeGone = !inside(".loupe");
          out.othersMoved = Object.keys(others).filter(function (key) { return key !== "ph:-1" && apart(others[key], point(key)) > 0; }).length;
          // The arrow keys move a mark by a pixel of the screen.
          var before = screenOf(point("ph:-1"));
          markNode("ph:-1").dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowRight", bubbles: true, cancelable: true }));
          return settle().then(function () {
            var after = screenOf(point("ph:-1"));
            out.key = [Number((after[0] - before[0]).toFixed(1)), Number((after[1] - before[1]).toFixed(1))];
          });
        });
      })
      .then(function () {
        inside(".tool.whole").click();
        return settle();
      })
      .then(function () {
        var box = inside(".photo").getBoundingClientRect();
        out.wholeView = [kit()._view.zoom, kit()._view.angle, Number(apart(screenOf([0, 0]), [box.left, box.top]).toFixed(1)), Number(apart(screenOf([1, 1]), [box.right, box.bottom]).toFixed(1))];
        out.touchActionWhole = getComputedStyle(inside(".photo")).touchAction;
        out.frameButton = Boolean(inside(".tool.frame"));
        return touchTest("whole");
      })
      .then(function () {
        // A double tap zooms about the place touched and places nothing.
        var box = inside(".photo").getBoundingClientRect();
        var screen = [box.left + box.width * 0.5, box.top + box.height * 0.45];
        var before = Object.assign({}, kit()._points);
        return wait(360).then(function () {
          var photo = inside(".photo.editable");
          photo.dispatchEvent(new MouseEvent("click", { bubbles: true, clientX: screen[0], clientY: screen[1] }));
          photo.dispatchEvent(new MouseEvent("click", { bubbles: true, clientX: screen[0] + 2, clientY: screen[1] + 1 }));
          return settle();
        }).then(function () {
          out.doubleTap = [kit()._view.zoom, Object.keys(before).filter(function (key) { return apart(before[key], point(key)) > 0; }).length];
        });
      })
      .then(function () {
        // Back to the marks that were found, and to the kit framed.
        kit()._points = saved;
        kit()._active = -1;
        return settle();
      })
      .then(function () { inside(".tool.frame").click(); return settle(); })
      .then(function () {
        // The correction: the mark of the pH tube a little along the tube.
        var node = markNode("ph:-1");
        var from = centre(node);
        var to = [from[0], from[1] - 12];
        fire(node, "pointerdown", from);
        fire(window, "pointermove", [from[0], from[1] - 6]);
        fire(window, "pointermove", to);
        fire(window, "pointerup", to);
        return settle();
      })
      .then(function () { out.corrected = Number(apart(point("ph:-1"), saved["ph:-1"]).toFixed(4)); });
  }
  if (has("analyse")) {
    var framing;
    chain = chain
      .then(function () {
        framing = inside(".photo img").style.transform;
        inside(".analyse").click();
        return until(function () { return inside(".verdict"); }, "the verdict");
      })
      .then(settle)
      .then(function () {
        var call = window.poolwiseKitCalls.filter(function (item) { return /analyze$/.test(item.type); }).pop();
        out.confirmed = call.confirmed;
        out.sent = Number(Math.max.apply(null, Object.keys(call.positions).map(function (key) {
          return Math.max.apply(null, call.positions[key].strips.map(function (at, index) { return apart(at, point(key + ":" + index)); }).concat([apart(call.positions[key].tube, point(key + ":-1"))]));
        })).toFixed(5));
        out.sameFraming = inside(".photo img").style.transform === framing;
        out.readings = texts(kit().shadowRoot, ".reading > .value");
        out.verdict = text(inside(".verdict"));
        out.issues = texts(kit().shadowRoot, ".issues li");
        out.warnings = texts(kit().shadowRoot, ".warnings li");
        out.faults = all(".mark.fault").map(function (node) { return node.getAttribute("data-key"); });
        out.fields = all(".field input").map(function (input) { return input.value; });
        out.compare = all(".compare").map(function (row) {
          return {
            name: row.getAttribute("aria-label"),
            strips: Array.prototype.map.call(row.querySelectorAll(".cell.strip"), function (cell) { return text(cell); }),
            gaps: row.querySelectorAll(".cell.gap").length,
            nearest: text(row.querySelector(".cell.nearest")),
            liquid: row.querySelector(".cell i").style.background,
            same: Array.prototype.every.call(row.querySelectorAll(".cell"), function (cell) { return cell.querySelector("i").style.background === row.querySelector(".cell i").style.background; }),
          };
        });
        out.compareHint = text(inside(".compare-hint"));
      });
  }
  if (has("pick")) {
    chain = chain
      .then(function () { inside('.compare.free_chlorine .cell.gap[data-value="2.25"]').click(); return settle(); })
      .then(function () {
        out.pickedGap = inside(".field.free_chlorine input").value;
        inside('.compare.free_chlorine .cell.strip[data-value="3"]').click();
        return settle();
      })
      .then(function () {
        out.picked = inside(".field.free_chlorine input").value;
        out.pickedCell = text(inside(".compare.free_chlorine .cell.picked"));
      });
  }
  if (has("log")) {
    chain = chain
      .then(function () { inside(".log").click(); return settle(); })
      .then(function () {
        if (!inside(".confirm")) return null;
        out.confirm = text(inside(".confirm span"));
        out.callsAtConfirm = window.poolwiseServiceCalls.length;
        if (has("stop")) return null;
        inside(".sure").click();
        return null;
      })
      .then(function () { return has("stop") ? null : until(function () { return inside(".logged"); }, "the logged reading"); })
      .then(function () {
        out.logged = text(inside(".logged"));
        out.calls = window.poolwiseServiceCalls.map(function (call) { return { name: call.domain + "." + call.service, data: call.data }; });
      });
  }
  if (has("again")) {
    chain = chain
      .then(function () { inside(".done").click(); return card.updateComplete; })
      .then(function () {
        // A photo with no kit in it: the marks of the last one are offered,
        // and are not analysed until they are checked.
        window.poolwiseKitTruth = null;
        root.querySelector(".kit-button").click();
        return card.updateComplete;
      })
      .then(function () { return until(function () { return inside(".tips"); }, "the tips again"); })
      .then(kitFile)
      .then(give)
      .then(function () {
        out.again = {
          found: text(inside(".found")),
          foundClass: inside(".found").className,
          marks: all(".mark").length,
          guesses: all(".mark.guess").length,
          ready: !inside(".analyse").disabled,
          whole: kit()._view.whole,
          uploads: window.poolwiseKitCalls.filter(function (call) { return /upload$/.test(call.type); }).length,
        };
        // The marks kept are those of the whole photo, not of the cut-out.
        out.again.off = Number(Math.max.apply(null, ["free_chlorine", "ph"].map(function (key) {
          return apart(truth().positions[key].tube, point(key + ":-1"));
        })).toFixed(3));
        inside(".reviewed-button").click();
        return settle();
      })
      .then(function () {
        out.again.reviewed = !inside(".analyse").disabled;
        // Locate again, now that there is a kit to find.
        window.poolwiseKitTruth = Object.assign(truth(), { confidence: "medium", reason: "covered", doubtful: ["ph:0"] });
        inside(".locate").click();
        return until(function () { return /doubt/.test(inside(".found").className); }, "the kit located again");
      })
      .then(settle)
      .then(function () {
        out.again.located = text(inside(".found"));
        out.again.doubts = all(".mark.doubt").map(function (node) { return node.getAttribute("data-key"); });
        out.again.framed = !kit()._view.whole;
        out.again.calls = window.poolwiseKitCalls.map(function (call) { return call.type.split("/").pop(); });
      });
  }
  return chain.then(function () {
    // Nothing of the panel sticks out of it.
    var frame = kit() ? kit().getBoundingClientRect() : null;
    if (frame) {
      out.kitWidth = Math.round(frame.width);
      out.over = all("*").filter(function (node) {
        if (node.closest(".photo")) return false;
        var box = node.getBoundingClientRect();
        return box.width && (box.right > frame.right + 0.5 || box.left < frame.left - 0.5);
      }).length;
    }
    return JSON.stringify(out);
  });
})()`;

// A photo that is chosen and not taken: through the input with no capture,
// turned as its EXIF data says, and made smaller when it is large.
export const photoProbe = () => `(function () {
  var card = document.querySelector("poolwise-card");
  var root = card.shadowRoot;
  var until = function (test, what) {
    var tries = 0;
    return new Promise(function (resolve, reject) {
      (function again() {
        var found = test();
        if (found) return resolve(found);
        if (++tries > 100) return reject(new Error("timed out waiting for " + what));
        setTimeout(again, 50);
      })();
    });
  };
  var kit = function () { return root.querySelector("poolwise-kit-photo"); };
  var inside = function (selector) { return kit() && kit().shadowRoot ? kit().shadowRoot.querySelector(selector) : null; };
  var prepare = customElements.get("poolwise-kit-photo").prepare;
  var jpeg = function (width, height, paint) {
    var canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    paint(canvas.getContext("2d"));
    return new Promise(function (resolve) { canvas.toBlob(resolve, "image/jpeg", 0.95); });
  };
  // The same bytes with EXIF data that says how the camera was held.
  var turned = function (blob, orientation) {
    return new Response(blob).arrayBuffer().then(function (buffer) {
      var exif = new Uint8Array([
        0xff, 0xe1, 0x00, 0x22, 0x45, 0x78, 0x69, 0x66, 0x00, 0x00,
        0x4d, 0x4d, 0x00, 0x2a, 0x00, 0x00, 0x00, 0x08, 0x00, 0x01,
        0x01, 0x12, 0x00, 0x03, 0x00, 0x00, 0x00, 0x01, 0x00, orientation, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00,
      ]);
      var bytes = new Uint8Array(buffer);
      return new File([bytes.slice(0, 2), exif, bytes.slice(2)], "photo.jpg", { type: "image/jpeg" });
    });
  };
  var read = function (url) {
    return new Promise(function (resolve, reject) {
      var image = new Image();
      image.onload = function () {
        var canvas = document.createElement("canvas");
        canvas.width = image.naturalWidth;
        canvas.height = image.naturalHeight;
        var context = canvas.getContext("2d");
        context.drawImage(image, 0, 0);
        var pixel = function (x, y) {
          var data = context.getImageData(Math.round(x * (canvas.width - 1)), Math.round(y * (canvas.height - 1)), 1, 1).data;
          return data[0] > 150 && data[2] < 100 ? "red" : data[2] > 150 && data[0] < 100 ? "blue" : "other";
        };
        resolve({ width: canvas.width, height: canvas.height, length: url.length, pixel: pixel });
      };
      image.onerror = reject;
      image.src = url;
    });
  };
  // Red on the left, blue on the right, wider than tall.
  var halves = function (context) {
    context.fillStyle = "rgb(230,20,20)";
    context.fillRect(0, 0, 200, 200);
    context.fillStyle = "rgb(20,20,230)";
    context.fillRect(200, 0, 200, 200);
  };
  var out = { turned: {} };
  var chain = Promise.resolve();
  [1, 3, 6, 8].forEach(function (orientation) {
    chain = chain
      .then(function () { return jpeg(400, 200, halves); })
      .then(function (blob) { return turned(blob, orientation); })
      .then(prepare)
      .then(read)
      .then(function (photo) {
        out.turned[orientation] = [
          photo.width, photo.height,
          photo.pixel(0.1, 0.1), photo.pixel(0.9, 0.9),
        ].join(" ");
      });
  });
  return chain
    .then(function () {
      // A photo of 12 megapixels, with detail that does not compress well.
      return jpeg(4000, 3000, function (context) {
        for (var y = 0; y < 3000; y += 40) {
          for (var x = 0; x < 4000; x += 40) {
            context.fillStyle = "rgb(" + (x * 7 + y) % 256 + "," + (x + y * 5) % 256 + "," + (x * 3 + y * 11) % 256 + ")";
            context.fillRect(x, y, 40, 40);
          }
        }
      });
    })
    .then(function (blob) { out.bigBytes = blob.size; return prepare(blob); })
    .then(read)
    .then(function (photo) {
      out.big = [photo.width, photo.height].join(" ");
      out.bigLength = photo.length;
      return prepare(new Blob(["not a photo"], { type: "image/jpeg" })).then(
        function () { out.notImage = "accepted"; },
        function (error) { out.notImage = error.message; }
      );
    })
    .then(function () {
      // Chosen from the library: the second input, which has no capture.
      root.querySelector(".kit-button").click();
      return card.updateComplete;
    })
    .then(function () { return until(function () { return inside(".tips"); }, "the tips"); })
    .then(function () { return jpeg(400, 200, halves); })
    .then(function (blob) { return turned(blob, 6); })
    .then(function (file) {
      var input = inside(".picker.library input");
      out.libraryCapture = input.getAttribute("capture");
      var transfer = new DataTransfer();
      transfer.items.add(file);
      input.files = transfer.files;
      input.dispatchEvent(new Event("change", { bubbles: true }));
      return until(function () { return inside(".photo.editable img") || inside(".photo.editable"); }, "the chosen photo");
    })
    .then(function () {
      var image = kit().shadowRoot.querySelector(".photo img");
      out.chosen = image ? image.getAttribute("src").slice(0, 23) : null;
      out.uploads = window.poolwiseKitCalls.filter(function (call) { return call.type === "poolwise/kit_photo/upload"; }).length;
      // The photo on screen is the one that was sent.
      return image ? read(image.getAttribute("src")) : null;
    })
    .then(function (photo) {
      out.sent = photo ? [photo.width, photo.height, photo.pixel(0.1, 0.1)].join(" ") : null;
      return JSON.stringify(out);
    });
})()`;
