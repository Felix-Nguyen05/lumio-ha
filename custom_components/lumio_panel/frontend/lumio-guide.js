// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2026 Felix Nguyễn (Nguyễn Tiến Thành)
// The Guide page of the dashboard: what people ask most, each with a picture of the panel. A step has the number that stands
// in the picture beside it. Loaded by lumio-guide-card in lumio-panel.js.
import {h, icon, openHa} from "./lumio-dom.js?v=7";
import {shot} from "./lumio-help.js?v=4";
import {Page} from "./lumio-page.js?v=12";

const PANEL = "/config/integrations/integration/lumio_panel";
const HEAD = {title: ["Hướng dẫn", "Guide"], sub: ["Số trong ảnh là chỗ cần chạm. Chạm vào ảnh để xem to.", "The numbers in a picture show where to touch. Touch a picture to see it larger."]};

/** all: also for people who are no administrator. The note and the button are about settings, so they see neither. shots: [picture, what it shows, the steps by number]. go: [button, where to]. */
const TOPICS = [
  {id: "arrange", all: true, icon: "ui_grid", title: ["Sắp xếp màn chính", "Arrange the main screen"],
    shots: [["arrange", ["Trang Giao diện trong Cài đặt của máy", "The Look page in the panel's Settings"],
      [["Chạm bánh răng ở cuối cột trái, rồi chọn Giao diện.", "Touch the gear at the end of the left column, then Look."],
        ["Chạm Mở. Kéo thẻ tới chỗ mới, chạm thẻ để đổi cỡ hoặc bỏ đi.", "Touch Open. Drag a tile to its new place, or touch it to resize or remove it."]]]],
    note: ["Xếp từ xa cũng được, ở trang Thiết bị.", "You can also do it from here, on the Devices page."], go: [["Mở trang Thiết bị", "Open Devices"], "devices"]},
  {id: "talk", all: true, icon: "sys_mic", title: ["Nói với Lumio", "Talk to Lumio"],
    text: ["Hẹn giờ và nhắn cả nhà cũng bằng câu nói: “hẹn giờ 10 phút”, “thông báo cả nhà xuống ăn cơm”.",
      "Timers and messages for everybody work by voice too: “set a timer for 10 minutes”, “announce that dinner is ready”."],
    shots: [["talk", ["Màn chính với nút micro ở cột trái", "The main screen with the microphone button in the left column"],
      [["Chạm nút micro rồi nói, ví dụ “tắt hết đèn”.", "Touch the microphone and speak, for example “turn off all the lights”."]]]],
    note: ["Máy báo chưa có trợ lý thì mở Cấu hình của máy, chọn Cài nhanh và kiểm tra.", "If the panel says it has no assistant, open the panel's Configure and choose Quick setup and check."],
    go: [["Mở cài đặt Lumio", "Open Lumio settings"], PANEL]},
  {id: "maintenance", all: true, icon: "sys_lock", title: ["Tạm khóa màn khi sửa nhà", "Lock a panel during repairs"],
    text: ["Bật bảo trì thì màn chỉ còn trang này, không ai bấm nhầm được thiết bị. Báo khói, gas và rò nước vẫn hiện.",
      "Under maintenance the panel shows only this page, so nobody switches anything by mistake. Smoke, gas and leak alarms still show."],
    shots: [["maintenance", ["Trang Đang bảo trì trên máy", "The maintenance page on the panel"],
      [["Xong việc thì chạm Tắt bảo trì, rồi nhập mã PIN Cài đặt.", "When the work is done, touch End maintenance and enter the Settings PIN."]]]],
    note: ["Bật và tắt cho từng máy ở trang Màn Lumio.", "Turn it on and off for each panel on the Lumio panels page."], go: [["Mở trang Màn Lumio", "Open Lumio panels"], "panels"]},
  {id: "hazard", all: true, icon: "sensor_smoke_alarm", title: ["Khi báo khói, gas, rò nước", "When there is smoke, gas or water"],
    text: ["Mọi màn Lumio kêu lặp lại và điện thoại được nhắc, tới khi có người bấm.", "Every Lumio panel sounds again and again and the phones are told, until somebody answers."],
    shots: [["hazard", ["Màn báo có khói trên máy", "The smoke alert on the panel"],
      [["Xem báo gì, ở đâu, từ lúc nào.", "See what it is, where, and since when."], ["Chạm Đã biết. Mọi màn và điện thoại thôi kêu.", "Touch I know. Every panel and phone stops sounding."]]]],
    note: ["Chọn cảm biến, điện thoại và nghe thử ở trang Màn Lumio.", "Choose sensors and phones, and try it, on the Lumio panels page."], go: [["Mở trang Màn Lumio", "Open Lumio panels"], "panels"]},
  {id: "energy", all: true, icon: "energy_home", title: ["Xem tiền điện", "See the cost of electricity"],
    shots: [["energy", ["Trang Năng lượng trên máy", "The Energy page on the panel"],
      [["Tiền điện tháng này, tính theo bậc thang EVN.", "The cost this month, by the EVN price tiers."]]]],
    note: ["Chưa có số thì mở Cấu hình của máy, chọn Tiền điện (EVN) để chọn cảm biến điện.", "If there is no number yet, open the panel's Configure and choose the energy sensor under Electricity cost (EVN)."],
    go: [["Mở cài đặt Lumio", "Open Lumio settings"], PANEL]},
  {id: "add", icon: "ui_add", title: ["Ghép thêm màn Lumio", "Add a Lumio panel"],
    shots: [["pair-open", ["Trang Kết nối trong Cài đặt của máy", "The Connections page in the panel's Settings"],
      [["Trên máy, chạm bánh răng rồi chọn Kết nối.", "On the panel, touch the gear, then Connections."], ["Chạm Ghép nối với Home Assistant.", "Touch Pair with Home Assistant."]]],
    ["pair-code", ["Mã ghép nối, địa chỉ và cổng trên máy", "The pairing code, host and port on the panel"],
      [["Bấm Ghép thêm màn ở dưới, rồi nhập mã 6 số này.", "Press Add a panel below, then enter this six-digit code."],
        ["Home Assistant không tự thấy máy thì nhập thêm địa chỉ và cổng.", "If Home Assistant does not find the panel, enter the host and the port too."]]]],
    note: ["Máy mới bật lần đầu đã hiện sẵn mã ở bước Home Assistant.", "A new panel shows the code by itself in the Home Assistant step of its setup."],
    go: [["Ghép thêm màn", "Add a panel"], "/config/integrations/dashboard/add?domain=lumio_panel"]},
  {id: "rooms", icon: "ui_home", title: ["Đưa thiết bị lên màn", "Put devices on the panels"],
    shots: [["rooms", ["Màn chính: các phòng ở cột trái, thẻ thiết bị bên phải", "The main screen: rooms in the left column, device tiles on the right"],
      [["Mỗi phòng trong Home Assistant là một trang trên máy.", "Each room in Home Assistant is a page on the panel."], ["Thiết bị đã gán phòng tự lên màn chính.", "Devices with a room come to the main screen by themselves."]]]],
    note: ["Màn bạn đã tự xếp thì Lumio giữ nguyên, thêm thẻ ở trang Thiết bị.", "Lumio leaves a screen you arranged as it is; add tiles to it on the Devices page."], go: [["Mở Khu vực", "Open Areas"], "/config/areas/dashboard"]},
  {id: "inverter", icon: "weather_sunny", title: ["Nối biến tần điện mặt trời", "Connect a solar inverter"],
    text: ["Dùng cho biến tần Luxpower, đang thử nghiệm. Trên máy, mở Cài đặt, Thiết bị trong nhà, Điện mặt trời, rồi chạm Thêm biến tần.",
      "For Luxpower inverters, a trial. On the panel open Settings, Home devices, Solar power, then touch Add inverter."],
    shots: [["inverter", ["Trang Nối biến tần trên máy", "The Connect an inverter page on the panel"],
      [["Nhập số sê-ri trên tem của cục Wi-Fi và của biến tần.", "Enter the serial numbers on the labels of the Wi-Fi dongle and of the inverter."],
        ["Chạm Tìm và đọc. Máy phải cùng mạng Wi-Fi với biến tần.", "Touch Find and read. The panel must be on the same Wi-Fi as the inverter."],
        ["So số hiện ra với màn của biến tần, đúng thì chạm Lưu.", "Compare the numbers with the screen of the inverter. If they match, touch Save."]]]],
    note: ["Số của biến tần tự có trong Home Assistant. Chọn số nào lên thẻ Điện mặt trời ở trang Thiết bị.", "Home Assistant gets the numbers by itself. Choose which ones stand on the Solar tile on the Devices page."],
    go: [["Mở trang Thiết bị", "Open Devices"], "devices"]},
  {id: "tuya", icon: "ui_devices", title: ["Thêm thiết bị Tuya", "Add Tuya devices"],
    text: ["Đèn, công tắc, ổ cắm, rèm Tuya chạy ngay trong mạng nhà, đang thử nghiệm.", "Tuya lights, switches, plugs and curtains run inside your home network, a trial."],
    shots: [["tuya", ["Trang Thiết bị Tuya trong Cài đặt của máy", "The Tuya devices page in the panel's Settings"],
      [["Trên máy, chạm bánh răng, chọn Thiết bị trong nhà, rồi Thiết bị Tuya.", "On the panel, touch the gear, then Home devices, then Tuya devices."],
        ["Chạm Quét mã để thêm, nhập User Code của app Smart Life hoặc Tuya Smart, rồi quét mã hiện ra bằng app đó.", "Touch Scan to add, enter the User Code of the Smart Life or Tuya Smart app, then scan the code that appears with that app."]]]],
    note: ["Thêm ngay từ Home Assistant cũng được: mở cài đặt Lumio, bấm nút thêm, chọn Thiết bị Tuya trong nhà.", "You can also add them from Home Assistant: open Lumio settings, press the add button and choose Tuya devices at home."],
    go: [["Mở cài đặt Lumio", "Open Lumio settings"], PANEL]},
  {id: "update", icon: "sys_update", title: ["Cập nhật máy", "Update a panel"],
    shots: [["update", ["Trang Cập nhật trong Cài đặt của máy", "The Updates page in the panel's Settings"],
      [["Trên máy, chạm bánh răng rồi chọn Máy và cập nhật.", "On the panel, touch the gear, then Panel and updates."], ["Chạm Mở màn Cập nhật hệ thống.", "Touch Open System updates."]]]],
    note: ["Trang Màn Lumio cập nhật được mọi máy, lần lượt từng máy.", "The Lumio panels page can update all panels, one after the other."], go: [["Mở trang Màn Lumio", "Open Lumio panels"], "panels"]},
  {id: "self-test", icon: "ui_check", title: ["Kiểm tra máy khi nghi hỏng", "Test a panel when something seems wrong"],
    text: ["Trên máy, mở Cài đặt, Máy và cập nhật, Thông tin máy, kéo xuống Tự kiểm tra máy.", "On the panel open Settings, Panel and updates, Device info, and scroll down to Self test."],
    shots: [["self-test", ["Trang Tự kiểm tra máy trên máy", "The Self test page on the panel"],
      [["Chạm Bắt đầu rồi làm theo chữ trên màn, mất chưa đầy một phút.", "Touch Start and do what the screen says. It takes less than a minute."],
        ["Xem phần nào chạy tốt, phần nào cần xem lại.", "See what works and what needs a look."]]]],
    note: ["Kết quả có ở trang riêng của màn, nhóm Máy và cập nhật. Ở đó cũng chụp được màn hình để gửi kèm báo lỗi.", "The result is on the page of the panel, under Panel and updates. There you can also take a picture of its screen for a report."],
    go: [["Mở trang Màn Lumio", "Open Lumio panels"], "panels"]},
  {id: "address", icon: "sys_link_off", title: ["Máy mất kết nối sau khi đổi mạng", "A panel is offline after a network change"],
    text: ["Đổi mạng hay bộ phát Wi-Fi thì địa chỉ của máy có thể đổi theo.", "With another network or router the address of the panel may change."],
    shots: [["address", ["Trang Thông tin máy trong Cài đặt của máy", "The Device info page in the panel's Settings"],
      [["Trên máy, chạm bánh răng rồi chọn Máy và cập nhật.", "On the panel, touch the gear, then Panel and updates."], ["Chọn Thông tin máy.", "Choose Device info."], ["Ghi lại địa chỉ IP này.", "Note this IP address."]]]],
    note: ["Mở cài đặt Lumio, bấm dấu ba chấm ở dòng của máy, chọn Cấu hình lại rồi nhập địa chỉ đó.", "Open Lumio settings, press the three dots beside the panel, choose Reconfigure and enter that address."],
    go: [["Mở cài đặt Lumio", "Open Lumio settings"], PANEL]},
];

class Guide extends Page {
  constructor(root, options) {
    super(root, options, "guide");
    this.draw();
  }
  acts = {
    to: el => this.el.querySelector("#" + el.dataset.id)?.scrollIntoView({behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth"}),
    go: el => el.dataset.id.startsWith("/") ? openHa(el.dataset.id) : this.open(el.dataset.id),
  };
  view() {
    const {lang} = this, topics = TOPICS.filter(({all}) => all || this.admin);
    return [h("header", {"data-k": "top"}, h("h1", {}, HEAD.title[lang]), h("p.sub", {}, HEAD.sub[lang])),
      h("nav.pills", {"data-k": "nav", "aria-label": HEAD.title[lang]}, topics.map(({id, title, icon: name}) => h("button.scene", {"data-a": "to", "data-id": id, "data-k": id}, icon(name), h("span", {}, title[lang])))),
      ...topics.map(topic => this.#topic(topic))];
  }
  #topic({id, title, text, shots, note, go: [label, path]}) {
    const {lang} = this;
    return h("section.topic", {id, "data-k": id}, h("h2", {}, title[lang]), text && h("p.sub", {}, text[lang]),
      shots.map(([name, alt, steps]) => h("div.how", {"data-k": name}, shot(this, name, alt[lang]), h("ol", {}, steps.map((step, i) => h("li", {}, h("i.n", {"aria-hidden": "true"}, String(i + 1)), h("span", {}, step[lang])))))),
      this.admin && h("div.foot", {}, icon("sys_info"), h("span", {}, note[lang]), h("button.btn", {"data-a": "go", "data-id": path}, label[lang])));
  }
}

/** @param {ShadowRoot} root @param {{hass: object, base: string}} options base: path of the dashboard */
export const mount = (root, options) => new Guide(root, options);
