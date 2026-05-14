var chatLog = document.getElementById("chat-log");

var chatForm = document.getElementById("chat-form");

var chatInput = document.getElementById("chat-input");


function appendMessage(sender, content) {

    var div = document.createElement("div");

    div.className = "msg msg-" + sender;

    var senderSpan = document.createElement("span");

    senderSpan.className = "sender";

    senderSpan.textContent = sender;

    var contentSpan = document.createElement("span");

    contentSpan.className = "content";

    contentSpan.textContent = content;

    div.appendChild(senderSpan);

    div.appendChild(contentSpan);

    chatLog.appendChild(div);

    chatLog.scrollTop = chatLog.scrollHeight;

}


function showEscalationOffer() {

    var existing = document.getElementById("escalation-offer");

    if (existing) {

        return;

    }

    var div = document.createElement("div");

    div.id = "escalation-offer";

    div.className = "escalation-offer";

    var yesBtn = document.createElement("button");

    yesBtn.textContent = "Yes, connect me to a human";

    yesBtn.onclick = function () {

        fetch("/chat/escalate", { method: "POST" }).then(function () {

            window.location.reload();

        });

    };

    var noBtn = document.createElement("button");

    noBtn.textContent = "No, keep trying";

    noBtn.onclick = function () {

        appendMessage("bot", "Okay, let me know how else I can help.");

        div.remove();

    };

    div.appendChild(yesBtn);

    div.appendChild(noBtn);

    chatLog.appendChild(div);

    chatLog.scrollTop = chatLog.scrollHeight;

}


if (chatForm) {

    chatForm.addEventListener("submit", function (e) {

        e.preventDefault();

        var message = chatInput.value.trim();

        if (!message) {

            return;

        }

        appendMessage("customer", message);

        chatInput.value = "";

        fetch("/chat/message", {

            method: "POST",

            headers: { "Content-Type": "application/json" },

            body: JSON.stringify({ message: message })

        })

        .then(function (res) { return res.json(); })

        .then(function (data) {

            if (data.reply) {

                appendMessage("bot", data.reply);

                lastMsgId = lastMsgId;

            }

            if (data.offer_escalation) {

                showEscalationOffer();

            }

        });

    });

}


if (conversationStatus === "escalated") {

    setInterval(function () {

        fetch("/chat/poll?since=" + lastMsgId)

        .then(function (res) { return res.json(); })

        .then(function (messages) {

            messages.forEach(function (msg) {

                appendMessage(msg.sender, msg.content);

                lastMsgId = msg.id;

            });

        });

    }, 3000);

}
