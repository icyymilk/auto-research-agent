/* global Zotero, Components */

const BRIDGE_VERSION = "1.0.1";
const PREFIX = "/paperclean-bridge";
const LINKED_ROOT = "/Users/cyx/Documents/ZoteroLinkedPapers";
const REGISTERED = [];

async function startup() {
  await Zotero.initializationPromise;
  if (!Zotero.Server || !Zotero.Server.Endpoints) {
    throw new Error("Zotero local server is unavailable");
  }
  register("/ping", ["GET", "POST"], async () => ({
    bridgeVersion: BRIDGE_VERSION,
    zoteroVersion: Zotero.version,
    userLibraryID: Zotero.Libraries.userLibraryID,
    capabilities: ["metadata", "collection", "linked_file"]
  }));

  register("/ingest", ["POST"], ingest);
  register("/verify", ["POST"], verify);
  Zotero.debug(`[PaperClean Bridge] ${BRIDGE_VERSION} started`);
}

function shutdown() {
  for (const path of REGISTERED) {
    delete Zotero.Server.Endpoints[path];
  }
  REGISTERED.length = 0;
  Zotero.debug("[PaperClean Bridge] stopped");
}

function install() {}
function uninstall() {}

function register(path, methods, handler) {
  const fullPath = PREFIX + path;
  const Endpoint = function () {};
  Endpoint.prototype = {
    supportedMethods: methods,
    supportedDataTypes: ["application/json"],
    permitBookmarklet: false,
    allowRequestsFromUnsafeWebContent: false,
    init: async function (request) {
      try {
        const result = await handler(request.data || {});
        return response(200, { ok: true, result });
      }
      catch (error) {
        Zotero.logError(error);
        return response(409, {
          ok: false,
          error: error && error.message ? error.message : String(error)
        });
      }
    }
  };
  Zotero.Server.Endpoints[fullPath] = Endpoint;
  REGISTERED.push(fullPath);
}

function response(status, payload) {
  return [status, "application/json", JSON.stringify(payload)];
}

function requireString(value, name) {
  if (typeof value !== "string" || !value.trim()) {
    throw new Error(`${name} is required`);
  }
  return value.trim();
}

function localFile(path) {
  if (!path.startsWith("/")) {
    throw new Error("pdfPath must be absolute");
  }
  if (!path.toLowerCase().endsWith(".pdf")) {
    throw new Error("pdfPath must end in .pdf");
  }
  const file = Components.classes["@mozilla.org/file/local;1"]
    .createInstance(Components.interfaces.nsIFile);
  file.initWithPath(path);
  if (!file.exists() || !file.isFile()) {
    throw new Error("pdfPath does not exist or is not a file");
  }
  file.normalize();
  const root = Components.classes["@mozilla.org/file/local;1"]
    .createInstance(Components.interfaces.nsIFile);
  root.initWithPath(LINKED_ROOT);
  if (!root.exists() || !root.isDirectory()) {
    throw new Error(`linked PDF root does not exist: ${LINKED_ROOT}`);
  }
  root.normalize();
  if (file.path !== root.path && !file.path.startsWith(root.path + "/")) {
    throw new Error(`pdfPath must stay under linked root: ${root.path}`);
  }
  return file;
}

function sha256(file) {
  const stream = Components.classes["@mozilla.org/network/file-input-stream;1"]
    .createInstance(Components.interfaces.nsIFileInputStream);
  const hash = Components.classes["@mozilla.org/security/hash;1"]
    .createInstance(Components.interfaces.nsICryptoHash);
  try {
    stream.init(file, -1, 0, 0);
    hash.init(hash.SHA256);
    hash.updateFromStream(stream, -1);
    return Array.from(hash.finish(false), char =>
      char.charCodeAt(0).toString(16).padStart(2, "0")
    ).join("");
  }
  finally {
    stream.close();
  }
}

function getCollection(key) {
  const collection = Zotero.Collections.getByLibraryAndKey(
    Zotero.Libraries.userLibraryID,
    requireString(key, "collectionKey")
  );
  if (!collection) {
    throw new Error(`collection not found: ${key}`);
  }
  return collection;
}

async function getParent(key) {
  const item = await Zotero.Items.getByLibraryAndKeyAsync(
    Zotero.Libraries.userLibraryID,
    requireString(key, "parentKey")
  );
  if (!item || !item.isTopLevelItem() || !item.isRegularItem()) {
    throw new Error(`bibliographic parent not found: ${key}`);
  }
  await item.loadAllData();
  return item;
}

function applyCreators(item, creators, fillOnly, updated) {
  if (!Array.isArray(creators) || !creators.length) return;
  if (fillOnly && item.getCreators().length) return;
  item.setCreators(creators);
  updated.push("creators");
}

function applyTags(item, tags, updated) {
  if (!Array.isArray(tags) || !tags.length) return;
  const existing = item.getTags();
  const names = new Set(existing.map(tag => String(tag.tag || "").toLocaleLowerCase()));
  const additions = tags.filter(tag => tag && tag.tag && !names.has(String(tag.tag).toLocaleLowerCase()));
  if (!additions.length) return;
  item.setTags(existing.concat(additions));
  updated.push("tags");
}

function applyFields(item, fields, fillOnly, updated, beforeFields = null) {
  const ignored = new Set(["title", "creators", "tags", "itemType", "key", "version"]);
  for (const [field, value] of Object.entries(fields || {})) {
    if (ignored.has(field) || value === null || value === undefined || value === "") continue;
    const fieldID = Zotero.ItemFields.getID(field);
    if (!fieldID || !Zotero.ItemFields.isValidForType(fieldID, item.itemTypeID)) continue;
    const current = item.getField(field);
    if (fillOnly && String(current || "").trim()) continue;
    if (current === value) continue;
    if (beforeFields) beforeFields[field] = current;
    item.setField(field, value);
    updated.push(field);
  }
  applyCreators(item, fields && fields.creators, fillOnly, updated);
  applyTags(item, fields && fields.tags, updated);
}

async function existingLinkedAttachment(parent, expectedPath) {
  if (!expectedPath) return null;
  for (const attachmentID of parent.getAttachments()) {
    const attachment = Zotero.Items.get(attachmentID);
    if (!attachment) continue;
    await attachment.loadAllData();
    const actualPath = await attachment.getFilePathAsync();
    if (
      attachment.attachmentLinkMode === Zotero.Attachments.LINK_MODE_LINKED_FILE
      && actualPath === expectedPath
    ) {
      return attachment;
    }
  }
  return null;
}

function linkModeName(attachment) {
  const mode = attachment.attachmentLinkMode;
  if (mode === Zotero.Attachments.LINK_MODE_LINKED_FILE) return "linked_file";
  if (mode === Zotero.Attachments.LINK_MODE_IMPORTED_FILE) return "imported_file";
  if (mode === Zotero.Attachments.LINK_MODE_LINKED_URL) return "linked_url";
  if (mode === Zotero.Attachments.LINK_MODE_IMPORTED_URL) return "imported_url";
  return "unknown";
}

async function verify(data) {
  const keys = Array.isArray(data.parentKeys) ? data.parentKeys : [];
  if (!keys.length || keys.length > 200) {
    throw new Error("parentKeys must contain 1..200 keys");
  }
  const items = [];
  for (const key of keys) {
    const parent = await getParent(key);
    const collectionKeys = parent.getCollections().map(id => {
      const collection = Zotero.Collections.get(id);
      return collection ? collection.key : null;
    }).filter(Boolean);
    const attachments = [];
    for (const attachmentID of parent.getAttachments()) {
      const attachment = Zotero.Items.get(attachmentID);
      if (!attachment) continue;
      await attachment.loadAllData();
      const absolutePath = await attachment.getFilePathAsync();
      attachments.push({
        key: attachment.key,
        content_type: attachment.attachmentContentType,
        link_mode: linkModeName(attachment),
        path: absolutePath || null
      });
    }
    items.push({
      parentKey: parent.key,
      title: parent.getField("title"),
      collectionKeys,
      attachments
    });
  }
  return { items };
}

async function ingest(data) {
  const collection = getCollection(data.collectionKey);
  const fields = data.fields || {};
  const desiredTitle = requireString(data.desiredTitle || fields.title, "desiredTitle");
  if (!/^【\d{4}\s+[^\u3011]+】\S/.test(desiredTitle)) {
    throw new Error("desiredTitle must use 【YEAR VENUE】Title format");
  }
  const pdfPath = data.pdfPath ? requireString(data.pdfPath, "pdfPath") : null;
  if (pdfPath) {
    const file = localFile(pdfPath);
    const expectedHash = requireString(data.pdfSha256, "pdfSha256").toLowerCase();
    if (!/^[0-9a-f]{64}$/.test(expectedHash) || sha256(file) !== expectedHash) {
      throw new Error("pdfSha256 does not match the linked file");
    }
  }

  let parent;
  let parentCreated = false;
  let attachment = null;
  let collectionAdded = false;
  const updatedFields = [];
  const before = {};

  try {
    if (data.parentKey) {
      parent = await getParent(data.parentKey);
      before.title = parent.getField("title");
      before.creators = parent.getCreators();
      before.tags = parent.getTags();
      before.collections = parent.getCollections();
      before.fields = {};

      if (before.title !== desiredTitle) {
        if (before.title !== data.expectedCurrentTitle) {
          throw new Error("STALE_PARENT: current title changed after preview");
        }
        parent.setField("title", desiredTitle);
        updatedFields.push("title");
      }
      applyFields(parent, fields, true, updatedFields, before.fields);
      const collections = new Set(parent.getCollections());
      if (!collections.has(collection.id)) {
        collections.add(collection.id);
        parent.setCollections(Array.from(collections));
        collectionAdded = true;
      }
      if (updatedFields.length || collectionAdded) {
        await parent.saveTx();
      }
    }
    else {
      const itemType = requireString(data.itemType, "itemType");
      parent = new Zotero.Item(itemType);
      parent.libraryID = Zotero.Libraries.userLibraryID;
      parent.setField("title", desiredTitle);
      updatedFields.push("title");
      applyFields(parent, fields, false, updatedFields);
      parent.setCollections([collection.id]);
      await parent.saveTx();
      parentCreated = true;
      collectionAdded = true;
    }

    if (pdfPath) {
      const existing = await existingLinkedAttachment(parent, pdfPath);
      if (existing) {
        attachment = { status: "present", key: existing.key };
      }
      else {
        const linked = await Zotero.Attachments.linkFromFile({
          file: pdfPath,
          parentItemID: parent.id,
          title: fields.title || desiredTitle,
          contentType: "application/pdf"
        });
        attachment = { status: "linked", key: linked.key };
      }
    }

    return {
      parentKey: parent.key,
      parentCreated,
      updatedFields,
      collectionAdded,
      attachment
    };
  }
  catch (error) {
    if (attachment && attachment.key) {
      const createdAttachment = await Zotero.Items.getByLibraryAndKeyAsync(
        Zotero.Libraries.userLibraryID,
        attachment.key
      );
      if (createdAttachment) await createdAttachment.eraseTx();
    }
    if (parentCreated && parent) {
      await parent.eraseTx();
    }
    else if (parent && before.title !== undefined) {
      parent.setField("title", before.title);
      for (const [field, value] of Object.entries(before.fields || {})) {
        parent.setField(field, value);
      }
      parent.setCreators(before.creators || []);
      parent.setTags(before.tags || []);
      parent.setCollections(before.collections || []);
      await parent.saveTx();
    }
    throw error;
  }
}
