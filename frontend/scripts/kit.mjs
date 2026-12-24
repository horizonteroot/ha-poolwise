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
          out.proposedReady = !inside(".analyse").disabled;
        });
    })
    .then(function () {
      out.kitCalls = window.poolwiseKitCalls.map(function (call) { return call.type.split("/").pop(); });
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
