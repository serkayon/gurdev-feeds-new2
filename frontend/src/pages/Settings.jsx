import React from "react";
import { useRef, useState, useEffect } from "react";
import { rawMaterial, configApi, auth } from "../api/client";
import Modal from "../components/Modal";
import PopupDialog from "../components/PopupDialog";
import usePinGate from "../hooks/usePinGate";
import { formatDateTimeIST } from "../utils/datetime";
import eyeoff from "../pages/assets/eye.png";
import eye from "../pages/assets/eye-off.png";
import { toast } from "react-toastify";
import { ToastContainer } from "react-toastify";
import "react-toastify/dist/ReactToastify.css";
import {  Scale, Dot } from "lucide-react";
import { Clock, Trash2, IdCard, Database ,Lock,SquarePen  } from "lucide-react";
import {
  formatRmLabel,
  formatRmSlotLabel,
  normalizeRmTypes,
  rmSlotNumber,
} from "../utils/names";
// Settings page for master data, recipes, and access PIN management.
const EMPTY_RECIPE_MATERIAL = { rm_name: "", quantity: "" };
const MAX_RECIPE_ID = 20;
const MAX_RM_TYPE_SLOTS = 20;

const initialRecipeForm = () => ({
  recipe_id: "",
  name: "",
  materials: [{ ...EMPTY_RECIPE_MATERIAL }],
});

const PIN_SCOPE_OPTIONS = [
  { value: "rm_entry_edit", label: "RM Entry Edit PIN" },
  { value: "rm_lab_edit", label: "RM Lab Edit PIN" },
  { value: "dispatch_edit", label: "Dispatch Edit PIN" },
  { value: "production_details_edit", label: "Production Details PIN" },
  { value: "production_report_access", label: "Production Report PIN" },
  { value: "recipe_access", label: "Recipe Access PIN" },
];

export default function Settings() {
  const { requestPin, pinDialog } = usePinGate();
  const [showPinModal, setShowPinModal] = useState(false);
  const [showNewPin, setShowNewPin] = useState(false);

  const [showConfirmPin, setShowConfirmPin] = useState(false);
  const [rmTypes, setRmTypes] = useState([]);
  const [recipes, setRecipes] = useState([]);
  const [newRmType, setNewRmType] = useState("");
  const [showEditRmType, setShowEditRmType] = useState(false);
  const [rmTypeError, setRmTypeError] = useState("");
  const [editingRmType, setEditingRmType] = useState(null);
  const [rmTypeFormName, setRmTypeFormName] = useState("");
  const [showAddRecipe, setShowAddRecipe] = useState(false);
  const [recipeError, setRecipeError] = useState("");
  const [editingRecipeDbId, setEditingRecipeDbId] = useState(null);
  const [viewingRecipe, setViewingRecipe] = useState(null);
  const [selectedRecipe, setSelectedRecipe] = useState(null);

  const [isEditingRecipe, setIsEditingRecipe] = useState(false);
  const [recipeForm, setRecipeForm] = useState(initialRecipeForm);
  const [popupMessage, setPopupMessage] = useState("");
  const [rmTypeToDelete, setRmTypeToDelete] = useState(null);
  const [recipeToDelete, setRecipeToDelete] = useState(null);
  const recipePanelRef = useRef(null);
  const [pinForm, setPinForm] = useState({
    pin_type: PIN_SCOPE_OPTIONS[0].value,
    current_pin: "",
    new_pin: "",
    confirm_pin: "",
  });
  const [pinError, setPinError] = useState("");
  const [pinSuccess, setPinSuccess] = useState("");
  const [pinSaving, setPinSaving] = useState(false);
  const [showRmPopup, setShowRmPopup] = useState(false);
  const [showError, setShowError] = useState(false);
  const load = () => {
    rawMaterial
      .listTypes()
      .then(({ data }) => setRmTypes(Array.isArray(data) ? data : []));
    configApi
      .recipes()
      .then(({ data }) => setRecipes(Array.isArray(data) ? data : []));
  };

  const namedRmTypes = normalizeRmTypes(rmTypes).sort(
    (a, b) => rmSlotNumber(a.rno) - rmSlotNumber(b.rno),
  );

  const usedRecipeIds = new Set(
    recipes
      .map((recipe) => Number(recipe?.recipe_id))
      .filter((value) => Number.isInteger(value) && value > 0),
  );


  const recipeIdOptions = Array.from(
    { length: MAX_RECIPE_ID },
    (_, index) => index + 1,
  ).filter(
    (id) => !usedRecipeIds.has(id) || id === Number(recipeForm.recipe_id),
  );


  const availableRecipeIds = Array.from(
    { length: MAX_RECIPE_ID },
    (_, index) => index + 1,
  ).filter((id) => !usedRecipeIds.has(id));

  useEffect(() => {
    load();
  }, []);
  useEffect(() => {
    if (recipeError) {
      recipePanelRef.current?.scrollTo({
        top: 0,
        behavior: "smooth",
      });
    }
  }, [recipeError]);
  const addRmType = async () => {
    if (!newRmType.trim()) return;

    try {
      await rawMaterial.addType(newRmType);
      setNewRmType("");
      load();
    } catch (err) {
      setPopupMessage(err?.response?.data?.detail || "Unable to add raw material type.");
    }
  };
  const handleClosePopup = () => {
    setShowRmPopup(false);
    setNewRmType("");
    setShowError(false);
  };
  const openEditRmTypeModal = (type) => {
    setEditingRmType(type);
    setRmTypeFormName(type?.name || "");
    setShowEditRmType(true);
  };

  const closeEditRmTypeModal = () => {
    setShowEditRmType(false);
    setEditingRmType(null);
    setRmTypeFormName("");
    setRmTypeError("");
  };

  const saveRmTypeEdit = async (e) => {
    e.preventDefault();
    setRmTypeError("");
    if (!editingRmType) return;
    const value = rmTypeFormName.trim();
    if (!value || value === editingRmType.name) {
      closeEditRmTypeModal();
      return;
    }
    try {
      await rawMaterial.updateType(editingRmType.id, value);
      closeEditRmTypeModal();
      load();
    } catch (err) {
      const detail =
        err?.response?.data?.detail || "Unable to update raw material type.";
      setRmTypeError(detail);
    }
  };

  const deleteRmType = async (type) => {
    setRmTypeToDelete(type);
  };

  const confirmDeleteRmType = async () => {
    if (!rmTypeToDelete) return;
    try {
      await rawMaterial.deleteType(rmTypeToDelete.id);
      setRmTypeToDelete(null);
      load();
    } catch (err) {
      const detail =
        err?.response?.data?.detail || "Unable to delete raw material type.";
      setRmTypeToDelete(null);
      setPopupMessage(detail);
    }
  };

  const addRecipeRow = () => {
    setRecipeForm((prev) => ({
      ...prev,
      materials: [...prev.materials, { ...EMPTY_RECIPE_MATERIAL }],
    }));
  };

  const removeRecipeRow = (index) => {
    setRecipeForm((prev) => ({
      ...prev,
      materials:
        prev.materials.length === 1
          ? [{ ...EMPTY_RECIPE_MATERIAL }]
          : prev.materials.filter((_, i) => i !== index),
    }));
  };

  const updateRecipeRow = (index, field, value) => {
    setRecipeForm((prev) => ({
      ...prev,
      materials: prev.materials.map((row, i) =>
        i === index ? { ...row, [field]: value } : row,
      ),
    }));
  };

const closeRecipeModal = () => {
  setShowAddRecipe(false);
  setEditingRecipeDbId(null);
  setRecipeError("");

  setSelectedRecipe(null);
  setIsEditingRecipe(false);
}

  // const openAddRecipeModal = () => {
  //   setEditingRecipeDbId(null)
  //   setRecipeForm({
  //     ...initialRecipeForm(),
  //     recipe_id: availableRecipeIds[0] ? String(availableRecipeIds[0]) : "",
  //   })
  //   setRecipeError('')
  //   setShowAddRecipe(true)
  // }

  const openAddRecipeModal = () => {
    setSelectedRecipe(null)
setIsEditingRecipe(false)
    setEditingRecipeDbId(null);

    setRecipeForm({
      ...initialRecipeForm(),
      recipe_id: availableRecipeIds[0] ? String(availableRecipeIds[0]) : "",
    });

    setRecipeError("");
    setShowAddRecipe(true);
  };
  const openEditRecipeModal = (recipe) => {
      console.log("EDIT RECIPE CLICKED");
      
  console.log("recipe =", recipe);
    const materials =
      Array.isArray(recipe?.materials) && recipe.materials.length > 0
        ? recipe.materials.map((item) => ({
            rm_name: item.rm_name || "",
            quantity: String(item.quantity ?? ""),
          }))
        : [{ ...EMPTY_RECIPE_MATERIAL }];

    setEditingRecipeDbId(recipe?.id ?? null);

    setRecipeForm({
      recipe_id: recipe?.recipe_id ? String(recipe.recipe_id) : "",
      name: recipe?.name || "",
      materials,
      created_at: recipe?.created_at || null,
    });
    setRecipeError("");
    
  };

  const handleSaveRecipe = async (e) => {
    e.preventDefault();
    setRecipeError("");
const emptyMaterial = recipeForm.materials.find(
  (item) =>
    !item.rm_name?.trim() ||
    !String(item.quantity).trim()
)

if (emptyMaterial) {
  setRecipeError(
    "Please select material and enter quantity for all rows."
  )

  recipePanelRef.current?.scrollTo({
    top: 0,
    behavior: "smooth",
  })

  return
}
    const materials = recipeForm.materials
      .map((item) => ({
        rm_name: (item.rm_name || "").trim(),
        quantity: item.quantity === "" ? NaN : parseFloat(item.quantity),
      }))
      .filter((item) => item.rm_name !== "" || !Number.isNaN(item.quantity));

    if (!recipeForm.name.trim()) {
      setRecipeError("Recipe name is required.");
      return;
    }
    if (materials.length === 0) {
      setRecipeError("Add at least one raw material.");
      return;
    }
    if (
      materials.some(
        (item) =>
          !item.rm_name || Number.isNaN(item.quantity) || item.quantity <= 0,
      )
    ) {
      setRecipeError(
        "Each row must include raw material and weight greater than 0.",
      );
      return;
    }
    
    const recipeId = Number(recipeForm.recipe_id);
    console.log("usedRecipeIds", [...usedRecipeIds]);
console.log("current recipeId", recipeId);
    if (
      !Number.isInteger(recipeId) ||
      recipeId < 1 ||
      recipeId > MAX_RECIPE_ID
    ) {
      setRecipeError(`Recipe ID must be between 1 and ${MAX_RECIPE_ID}.`);
      return;
    }
    
    // if (editingRecipeDbId) {
    //   if (recipeId !== editingRecipeDbId ) {
    //     setRecipeError(`Recipe ID ${recipeId} is already in use.`);
    //     return;
    //   }
    // } else if (usedRecipeIds.has(recipeId)) {
    //   setRecipeError(`Recipe ID ${recipeId} is already in use.`);
    //   return;
    // }

    try {
      if (editingRecipeDbId) {

        await configApi.updateRecipe(editingRecipeDbId, {
          recipe_id: recipeId,
          name: recipeForm.name.trim(),
          materials,
        });
        setIsEditingRecipe(false);
        setSelectedRecipe(null);
        setRecipeError("");

        toast.success("Recipe updated successfully");
      } else {
        await configApi.addRecipe({
          recipe_id: Number(recipeForm.recipe_id),
          name: recipeForm.name.trim(),
          materials,
        });
          setSelectedRecipe(null);
  setIsEditingRecipe(false);
  setRecipeError("");

  toast.success("Recipe added successfully");
      }

      closeRecipeModal();
      load();
    } catch (err) {
      const detail =
        err?.response?.data?.detail ||
        `Unable to ${editingRecipeDbId ? "update" : "add"} recipe.`;
      setRecipeError(detail);
    }
  };

  const deleteRecipe = async (recipe) => {
    setRecipeToDelete(recipe);
  };

  const openViewRecipeModal = (recipe) => {
    setViewingRecipe(recipe || null);
  };

  const closeViewRecipeModal = () => {
    setViewingRecipe(null);
  };

  const confirmDeleteRecipe = async () => {
    if (!recipeToDelete) return;
    try {
      await configApi.deleteRecipe(recipeToDelete.id);
      setRecipeToDelete(null);
      closeRecipeModal();
      load();
    } catch (err) {
      const detail = err?.response?.data?.detail || "Unable to delete recipe.";
      setRecipeToDelete(null);
      setPopupMessage(detail);
    }
  };
  const handleClosePinModal = () => {
    setShowPinModal(false);

    // Reset form fields
    setPinForm({
      pin_type: PIN_SCOPE_OPTIONS[0].value,
      current_pin: "",
      new_pin: "",
      confirm_pin: "",
    });

    // Clear messages
    setPinError("");
    setPinSuccess("");

    // Reset eye toggle (optional but clean)
    setShowNewPin(false);
    setShowConfirmPin(false);
  };

  const changePin = async (e) => {
    e.preventDefault();
    setPinError("");
    setPinSuccess("");

    if (
      !/^\d{4}$/.test(pinForm.current_pin) ||
      !/^\d{4}$/.test(pinForm.new_pin)
    ) {
      setPinError("PIN must be exactly 4 digits.");
      return;
    }
    if (pinForm.new_pin !== pinForm.confirm_pin) {
      setPinError("New PIN and confirm PIN do not match.");
      return;
    }
    if (pinForm.current_pin === pinForm.new_pin) {
      setPinError("New PIN must be different from current PIN.");
      return;
    }

    try {
      setPinSaving(true);
      await auth.changePin(
        pinForm.current_pin,
        pinForm.new_pin,
        pinForm.pin_type,
      );
      const selectedScope = PIN_SCOPE_OPTIONS.find(
        (item) => item.value === pinForm.pin_type,
      );
      setPinSuccess(
        `${selectedScope?.label || "Selected"} updated successfully.`,
      );
      setPinForm({
        pin_type: pinForm.pin_type,
        current_pin: "",
        new_pin: "",
        confirm_pin: "",
      });
    } catch (err) {
      setPinError(err?.response?.data?.detail || "Unable to update PIN.");
    } finally {
      setPinSaving(false);
    }
  };

  return (
    <div className="pb-2 md:pb-28 lg:pb-0">
          <ToastContainer />
      <div className="flex items-center justify-between ">
    
        <h1 className="text-xl text-left font-semibold mb-3">Settings</h1>
        <div>
       <button
  onClick={() => setShowPinModal(true)}
  className="flex  mb-3 items-center justify-center gap-2 bg-[#245658] hover:bg-[#1d4446] text-white text-sm font-medium px-4 md:px-6 py-2 rounded-lg shadow-md transition w-full sm:w-auto"
>
  <Lock size={16} strokeWidth={2} />
  <span>Change Access Pin</span>
</button>
        </div>

        {/* Modal */}
        {showPinModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
            {/* Modal Box */}
            <div className="bg-white w-full max-w-lg rounded-xl shadow-2xl p-3 lg:p-6 relative animate-fadeIn m-4">
              {/* Close Button */}
              <button
                onClick={handleClosePinModal}
                className="absolute top-3 right-3 text-gray-500 hover:text-black text-lg font-bold"
              >
                ✕
              </button>

              <h2 className="text-lg font-semibold mb-5 text-gray-800">
                Update Access PIN
              </h2>

              <form onSubmit={changePin} className="space-y-4">
                <div>
                  <label className="block text-sm text-gray-600 mb-1">
                    PIN Type
                  </label>
                  <select
                    value={pinForm.pin_type}
                    onChange={(e) =>
                      setPinForm((f) => ({
                        ...f,
                        pin_type: e.target.value,
                      }))
                    }
                    className="w-full border border-gray-300 px-3 py-2 rounded-lg focus:ring-2 focus:ring-[#245658] focus:outline-none"
                  >
                    {PIN_SCOPE_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                </div>

                {/* Current PIN */}
                <div>
                  <label className="block text-sm text-gray-600 mb-1">
                    Current PIN
                  </label>
                  <input
                    type="password"
                    inputMode="numeric"
                    maxLength={4}
                    value={pinForm.current_pin}
                    onChange={(e) =>
                      setPinForm((f) => ({
                        ...f,
                        current_pin: e.target.value
                          .replace(/\D/g, "")
                          .slice(0, 4),
                      }))
                    }
                    className="w-full border border-gray-300 px-3 py-2 rounded-lg focus:ring-2 focus:ring-[#245658] focus:outline-none"
                    placeholder="1234"
                    required
                  />
                </div>

                {/* New PIN */}
                <div className="relative">
                  <label className="block text-sm text-gray-600 mb-1">
                    New PIN
                  </label>
                  <input
                    type={showNewPin ? "text" : "password"}
                    inputMode="numeric"
                    maxLength={4}
                    value={pinForm.new_pin}
                    onChange={(e) =>
                      setPinForm((f) => ({
                        ...f,
                        new_pin: e.target.value.replace(/\D/g, "").slice(0, 4),
                      }))
                    }
                    className="w-full border border-gray-300 px-3 py-2 pr-10 rounded-lg focus:ring-2 focus:ring-[#245658] focus:outline-none"
                    placeholder="New 4-digit PIN"
                    required
                  />

                  {/* Eye Icon */}
                  <img
                    src={showNewPin ? eyeoff : eye}
                    alt="toggle"
                    onClick={() => setShowNewPin(!showNewPin)}
                    className="absolute right-3 top-9 w-5 h-5 cursor-pointer"
                  />
                </div>

                {/* Confirm PIN */}
                <div className="relative">
                  <label className="block text-sm text-gray-600 mb-1">
                    Confirm PIN
                  </label>
                  <input
                    type={showConfirmPin ? "text" : "password"}
                    inputMode="numeric"
                    maxLength={4}
                    value={pinForm.confirm_pin}
                    onChange={(e) =>
                      setPinForm((f) => ({
                        ...f,
                        confirm_pin: e.target.value
                          .replace(/\D/g, "")
                          .slice(0, 4),
                      }))
                    }
                    className="w-full border border-gray-300 px-3 py-2 pr-10 rounded-lg focus:ring-2 focus:ring-[#245658] focus:outline-none"
                    placeholder="Re-enter new PIN"
                    required
                  />

                  {/* Eye Icon */}
                  <img
                    src={showConfirmPin ? eyeoff : eye}
                    alt="toggle"
                    onClick={() => setShowConfirmPin(!showConfirmPin)}
                    className="absolute right-3 top-9 w-5 h-5 cursor-pointer"
                  />
                </div>

                <button
                  type="submit"
                  disabled={pinSaving}
                  className="w-full bg-[#245658] hover:bg-[#1d4446] text-white py-2 rounded-lg transition disabled:opacity-60"
                >
                  {pinSaving ? "Updating..." : "Update PIN"}
                </button>

                {pinError && (
                  <div className="bg-red-100 text-red-800 px-3 py-2 rounded text-sm border border-red-300">
                    {pinError}
                  </div>
                )}

                {pinSuccess && (
                  <div className="bg-green-100 text-green-800 px-3 py-2 rounded text-sm border border-green-300">
                    {pinSuccess}
                  </div>
                )}
              </form>
            </div>
          </div>
        )}
      </div>
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-3">
        {/* RM TYPES - LEFT COLUMN */}
        <div className="border border-gray-400 rounded-lg p-4 col-span-12 xl:col-span-3 ">
          <div className="flex items-center justify-between gap-3">
            <h2 className="font-bold mb-3">Raw Materials </h2>
            <button
              onClick={() => setShowRmPopup(true)}
              className="bg-[#245658] hover:bg-[#1d4446] text-white px-4 py-2 rounded-md text-sm font-medium transition"
            >
              + Add RM
            </button>
          </div>
          {showRmPopup && (
            <div
              className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 "
              onClick={handleClosePopup}
            >
              <div
                className="bg-white w-[400px] rounded-xl shadow-lg sm:m-1 m-4"
                onClick={(e) => e.stopPropagation()}
              >
                {/* HEADER */}
                <div className="flex items-center justify-between px-4 py-3 border-b">
                  <h2 className="text-lg font-semibold">
                    Add Raw Material
                  </h2>

                  <button
                    onClick={handleClosePopup}
                    className="text-gray-700 hover:text-black text-lg"
                  >
                    ✕
                  </button>
                </div>

                {/* BODY */}
                <div className="p-4 space-y-2">
                  <label className="block text-sm text-black mb-1">
                    Enter Raw Material 
                  </label>
                  <input
                    value={newRmType}
                    onChange={(e) => {
                      setNewRmType(e.target.value);
                      if (e.target.value.trim()) setShowError(false); // ✅ remove error while typing
                    }}
                    placeholder="Enter RM Type"
                    className={`w-full border border-gray-600 px-3 py-2 rounded ${
                      showError ? "border-red-400" : "border-gray-300"
                    }`}
                  />

                  {/* ERROR ONLY AFTER CLICK */}
                  {showError && (
                    <p className="text-xs text-red-500">
                      Raw Material is required
                    </p>
                  )}
                </div>

                {/* FOOTER */}
                <div className="flex justify-end gap-2 px-4 py-3 border-t">
                  <button
                    onClick={handleClosePopup}
                    className="px-4 py-2 border border-gray-600 rounded"
                  >
                    Cancel
                  </button>

                  <button
                    onClick={() => {
                      if (!newRmType.trim()) {
                        setShowError(true);
                        return;
                      }

                      addRmType();
                      handleClosePopup();
                    }}
                    className="px-4 py-2 bg-[#245658] text-white rounded"
                  >
                    Add RM
                  </button>
                </div>
              </div>
            </div>
          )}
          {/* <div className="flex gap-2 mb-3">
            <input
              value={newRmType}
              onChange={(e)=>setNewRmType(e.target.value)}
              placeholder="Enter RM Type"
              className="border px-3 py-2 rounded flex-1"
            />
            <button
              onClick={addRmType}
              className="bg-[#245658] text-white px-4 py-2 rounded"
            >
              Add
            </button>
          </div> */}
          <div className="mt-4">
            <div className="flex items-center justify-between mb-3 ">
              <p className="text-sm font-semibold text-slate-700">
                Available Raw Materials
              </p>

              <span className="bg-[#245658]/10 text-[#245658] px-3 py-1 rounded-full text-xs font-medium">
                {namedRmTypes.length}
              </span>
            </div>

            <div className="space-y-3 ">
              {namedRmTypes.length === 0 ? (
                <div className="bg-white border border-dashed border-slate-300 rounded-xl p-6 text-center">
                  <p className="text-sm text-slate-500">
                    No raw material types found
                  </p>
                </div>
              ) : namedRmTypes.map((rm,index) => (
  <div
    key={rm.id}
    className="bg-white border border-slate-200 rounded-2xl p-3 shadow-md transition-all"
  >
    <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
<div className="flex items-center gap-2">
  <div
    className="
      w-5 h-5
      rounded-full
      bg-[#245658]/10
      text-[#245658]
      text-xs
      font-semibold
      flex
      items-center
      justify-center
      flex-shrink-0
    "
  >
    {index + 1}
  </div>

  <p className="text-sm font-semibold text-slate-800 break-all lg:w-[80px]">
  {rm.name}
  </p>
</div>

      <div className="flex gap-2 flex-wrap">
        <button
          type="button"
          onClick={() =>
            requestPin(() => openEditRmTypeModal(rm), {
              title: "PIN Required",
              message: "Enter PIN to edit raw material type.",
            })
          }
          className="px-4 py-1 rounded-lg bg-[#306d6f] font-medium text-white text-xs"
        >
          Edit
        </button>

        <button
          type="button"
          onClick={() =>
            requestPin(() => deleteRmType(rm), {
              title: "PIN Required",
              message: "Enter PIN to delete raw material type.",
            })
          }
          className="px-3 py-1 rounded-lg bg-red-50 border border-red-200 text-red-600 text-xs font-medium hover:bg-red-100"
        >
          Delete
        </button>
      </div>
    </div>
  </div>
))
  }

 
            </div>
          </div>
        </div>

        {/* RECIPES - RIGHT COLUMN */}

        <div className="border border-gray-400 rounded-2xl p-3  shadow-sm col-span-12 md:col-span-12 xl:col-span-9">
          <div className="flex items-center justify-between ">
        
              <h2 className="font-bold text-slate-800">Product</h2>

       
            <button
              onClick={openAddRecipeModal}
              className="bg-[#245658] hover:bg-[#1d4446] text-white px-4 py-2 rounded-md text-sm font-medium transition"
            >
              + Add Product
            </button>
          </div>

          <div className="rounded-md p-2 bg-slate-50 ">
            
           <div className="flex items-center justify-between">
              <p className="text-sm font-semibold text-slate-700">
    Available Product
  </p>

  <span className="bg-[#245658]/10 text-[#245658] px-3 py-1 rounded-full text-xs font-medium mt-1">
    {recipes.length}
  </span>
</div>
            <div >
              {recipes.length === 0 ? (
                <p className="text-sm text-slate-500">No recipes found.</p>
              ) : (
       <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-2 mt-3">
 {[...recipes]
  .sort((a, b) => Number(a.recipe_id) - Number(b.recipe_id))
  .map((recipe) => (
 <div
  key={recipe.id}
   className="bg-white border border-gray-200 rounded-2xl p-2 shadow-md">
      {/* Header */}
 <div className="px-3 pt-2 pb-1">
  <div className="flex items-start justify-between">
    <div>
  <p className="text-sm font-semibold text-slate-800 break-all max-w-[140px]">
        {recipe.recipe_id} - {recipe.name}
      </p>

      <p className="text-[10px] text-slate-500">
        {recipe.last_modified_at
          ? formatDateTimeIST(recipe.last_modified_at)
          : "N/A"}
      </p>
    </div>

    <button
      onClick={() =>
        requestPin(
          () => {
            openEditRecipeModal(recipe);
            setSelectedRecipe(recipe);
            setIsEditingRecipe(true);
          },
          {
            title: "Recipe PIN Required",
            message: "Enter Recipe Access PIN",
            pinType: "recipe_access",
          }
        )
      }
      className="bg-[#245658] text-white w-7 h-7 rounded-lg flex items-center justify-center"
    >
  <SquarePen size={15} />
    </button>
  </div>
</div>
<div className="border-t border-dashed border-gray-500 mx-2 my-1" />

      {/* Materials */}
     <div className="px-3 pb-3">
  {recipe.materials?.slice(0, 5).map((item, index) => (
    <div
      key={index}
      className="flex justify-between items-center py-1"
    >
      <span className="text-xs font-normal text-slate-700 uppercase">
        {item.rm_name}
      </span>

      <span className="text-xs font-normal text-slate-800">
        {item.quantity} kg
      </span>
    </div>
  ))}
</div>

    </div>
  ))}
</div>


              )}
            </div>
          </div>
        </div>

{isEditingRecipe && selectedRecipe && (
  <div
    className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4 "
    onClick={() => {
      setSelectedRecipe(null);
      setIsEditingRecipe(false);
      setShowAddRecipe(false);
    }}
  >
             <div
      ref={recipePanelRef}
className="
bg-white
rounded-2xl
shadow-xl
w-full
max-w-2xl
max-h-[85vh] 
h-auto
flex
flex-col
overflow-y-auto
mb-20
sm:mb-5
md:mb-0
"      onClick={(e) => e.stopPropagation()}
    >
            <div className="bg-white border border-gray-300 rounded-2xl shadow-sm ">
           <div className="p-4 border-b bg-slate-50 flex items-center justify-between">
  <h2 className="font-semibold text-slate-800">
    {isEditingRecipe ? "Edit " : "Recipe Details"}
  </h2>

  <button
    onClick={() => {
      setSelectedRecipe(null);
      setIsEditingRecipe(false);
      setShowAddRecipe(false);
    }}
    className="text-xl text-slate-500 hover:text-slate-700"
  >
    ✕
  </button>
</div>
{showAddRecipe ? (
  <div className="p-8 text-center text-gray-500">
   Select a recipe to edit or click "Add Recipe" to create a new one.
  </div>
) : !selectedRecipe ? (
                <div className="p-8 text-center text-gray-500">
                  Select Recipe
                </div>
              ) : isEditingRecipe ? (
             
                  <form
  onSubmit={handleSaveRecipe}
  className="flex flex-col h-full"
>
  <div className="flex-1 overflow-y-auto p-4 space-y-2">
                  {recipeError && (
                    <div className="bg-red-100 text-red-800 px-3 py-2 rounded">
                      {recipeError}
                    </div>
                  )}
<div className="grid grid-cols-1 sm:grid-cols-12 gap-3">
  <div className="sm:col-span-4">
    <label className="block text-sm mb-1">Product ID</label>

    <select
      value={recipeForm.recipe_id}
      onChange={(e) =>
        setRecipeForm((prev) => ({
          ...prev,
          recipe_id: e.target.value,
        }))
      }
      className="w-full border rounded-lg px-3 py-2"
    >
      {recipeIdOptions.map((id) => (
        <option key={id} value={id}>
          {id}
        </option>
      ))}
    </select>
  </div>

  <div className="sm:col-span-8">
    <label className="block text-sm mb-1">Product Type</label>

    <input
      value={recipeForm.name}
      onChange={(e) =>
        setRecipeForm((prev) => ({
          ...prev,
          name: e.target.value,
        }))
      }
      className="w-full border rounded-lg px-3 py-2"
    />
  </div>
</div>

        {/* Materials Header */}
<div className="flex items-center justify-between">
  
    <label className="block text-sm font-semibold text-slate-700">
      Recipe Materials
    </label>


  <div className="flex items-center gap-2">
    {selectedRecipe && (
      <button
        type="button"
        onClick={() => setRecipeToDelete(selectedRecipe)}
        className="
          px-3 py-1.5
          text-xs font-medium
          rounded-md
          bg-red-50
          text-red-600
          border border-red-200
          hover:bg-red-100
          transition
        "
      >
        Delete
      </button>
    )}

    <button
      type="button"
      onClick={addRecipeRow}
      className="
        px-3 py-1.5
        text-xs font-medium
        rounded-md
        bg-[#245658]
        text-white
        hover:bg-[#1d4748]
        transition
      "
    >
      + Add
    </button>
  </div>
</div>

{/* Materials List */}
<div >
  {recipeForm.materials.map((material, index) => (
<div
  key={index}

>
  <div className="grid grid-cols-12 gap-3 mb-2 items-end">
    
    <div className="col-span-12 md:col-span-7 ">
    

      <select
        value={material.rm_name}
        onChange={(e) =>
          updateRecipeRow(index, "rm_name", e.target.value)
        }
        className="w-full border rounded-lg px-3 py-2"
      >
        <option value="">Select Material</option>

        {namedRmTypes.map((rm) => (
          <option key={rm.id} value={rm.name}>
            {formatRmLabel(rm.name)}
          </option>
        ))}
      </select>
    </div>

    <div className="col-span-8 md:col-span-3">
    
      <input
        type="number"
        step="any"
        min="0"
        value={material.quantity}
        onChange={(e) =>
          updateRecipeRow(index, "quantity", e.target.value)
        }
        className="w-full border rounded-lg px-3 py-2"
      />
    </div>

    <div className="col-span-4 md:col-span-2">
      <button
        type="button"
        onClick={() => removeRecipeRow(index)}
        className="w-full h-[42px] bg-red-50 text-red-600 border border-red-200 rounded-lg"
      >
        X
      </button>
    </div>
  </div>
</div>

  ))}
</div>
</div>
<div
  className="
    sticky
    bottom-0
    bg-white
    border-t
    p-4
    flex
    justify-end
    gap-2
    
    md:pb-4
  "
>                 
 <button
                      type="button"
                      onClick={() => {
                        setIsEditingRecipe(false);
                        setSelectedRecipe(null);
                      }}
                      className="px-4 border rounded-lg"
                    >
                      Cancel
                    </button>
                       <button
                      type="submit"
                      className="p-5 bg-[#245658] text-white py-2 rounded-lg"
                    >
                      Save Changes
                    </button>

                   
                  </div>
                </form>
              ) : (
            <div className="p-4 sm:p-5">
  {/* Recipe Name */}
  <div className="mb-1">
    <h3 className="text-lg font-semibold text-slate-800">
         {selectedRecipe.recipe_id}-{selectedRecipe.name}
    </h3>

    <div className="mt-2 border-b border-dashed border-slate-300" />
  </div>

  {/* Materials */}
<div className="space-y-1 max-h-[800px] overflow-y-auto pr-2">    
    {selectedRecipe.materials?.map((item, index) => (
      <div key={index}>
        <div className="flex items-center justify-between gap-3 py-2">
          
          {/* Left Side */}
          <div className="flex items-center gap-3 min-w-0 flex-1">
            
            {/* Green ID Circle */}
            <div className="w-8 h-8 rounded-full bg-[#245658] text-white flex items-center justify-center text-xs font-semibold flex-shrink-0">
              {item.id}
            </div>

      

            {/* Material Name */}
            <div className="min-w-0">
              <p className="text-sm font-medium text-slate-800 break-words">
              {item.rm_name}
              </p>
            </div>
          </div>

          {/* Quantity */}
          <div className="flex items-center gap-2 flex-shrink-0">
            <Scale
              size={16}
              className="text-[#245658]"
            />

            <span className="font-semibold text-[#245658] text-sm">
              {item.quantity} Kg
            </span>
          </div>
        </div>

        {/* Dashed Divider */}
        {index !== selectedRecipe.materials.length - 1 && (
          <div className="flex items-center gap-2">
            <Dot
              size={18}
              className="text-[#245658]"
            />
            <div className="flex-1 border-b border-dashed border-slate-300" />
            <Dot
              size={18}
              className="text-[#245658]"
            />
          </div>
        )}
      </div>
    ))}
  </div>
</div>
              )}
            </div>

          </div>
        </div>
)}
        {/* <Modal
          open={Boolean(viewingRecipe)}
          onClose={closeViewRecipeModal}
          title="Recipe Details"
        >
          {viewingRecipe && (
            <div className="space-y-4">
              <div className="bg-slate-50 border border-slate-200 rounded-md px-3 py-2">
                <p className="text-sm font-semibold text-slate-800  break-words line-clamp-3">
                  {viewingRecipe.name}
                </p>
                <p className="text-xs text-slate-500 mt-1">
                  Recipe ID: {viewingRecipe.id ?? "—"}
                </p>
                <p className="text-xs text-slate-500 mt-1">
                  Last Modified:{" "}
                  {viewingRecipe.last_modified_at
                    ? formatDateTimeIST(viewingRecipe.last_modified_at)
                    : "N/A"}
                </p>
              </div>
              <div>
                <p className="text-sm font-medium text-slate-700 mb-2">
                  Materials (
                  {Array.isArray(viewingRecipe.materials)
                    ? viewingRecipe.materials.length
                    : 0}
                  )
                </p>
                {Array.isArray(viewingRecipe.materials) &&
                viewingRecipe.materials.length > 0 ? (
                  <div className="max-h-[260px] overflow-y-auto overflow-x-auto rounded border border-slate-200">
                    <table className="w-full text-sm">
                      <thead className="bg-slate-100 text-slate-700">
                        <tr>
                          <th className="px-3 py-2 text-left border-b border-slate-200">
                            Raw Material
                          </th>
                          <th className="px-3 py-2 text-right border-b border-slate-200">
                            Weight (kg)
                          </th>
                          <th className="px-3 py-2 text-left border-b border-slate-200">
                            Last Modified
                          </th>
                        </tr>
                      </thead>
                      <tbody>
                        {viewingRecipe.materials.map((item, idx) => (
                          <tr
                            key={`view-recipe-${viewingRecipe.id || viewingRecipe.name}-${idx}`}
                            className="border-b border-slate-100 last:border-b-0"
                          >
                            <td className="px-3 py-2 text-slate-700">
                              {item.rm_name}
                            </td>
                            <td className="px-3 py-2 text-right text-slate-700">
                              {item.quantity}
                            </td>
                            <td className="px-3 py-2 text-slate-600">
                              {item.last_modified_at
                                ? formatDateTimeIST(item.last_modified_at)
                                : "N/A"}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <p className="text-sm text-slate-500">No materials added.</p>
                )}
              </div>
              <div className="flex justify-end">
                <button
                  type="button"
                  onClick={closeViewRecipeModal}
                  className="px-4 py-2 rounded border border-gray-400 text-sm text-gray-800 hover:bg-gray-100"
                >
                  Close
                </button>
              </div>
            </div>
          )}
        </Modal> */}

        <Modal
          open={showEditRmType}
          onClose={closeEditRmTypeModal}
          title="Edit Raw Material "
        >
          <form
            onSubmit={saveRmTypeEdit}
            className="space-y-4 relative pb-16 sm:pb-0"
          >
            {rmTypeError && (
              <div className="bg-red-100 text-red-800 px-4 py-3 rounded-lg text-sm border border-red-300">
                {rmTypeError}
              </div>
            )}
        
            <div>
              <label className="block text-sm text-black mb-1">
                Raw Material  Name
              </label>
              <input
                type="text"
                value={rmTypeFormName}
                onChange={(e) => setRmTypeFormName(e.target.value)}
                className="w-full px-3 py-2 rounded border border-gray-300"
                placeholder="Enter RM type name"
                required
              />
            </div>
            {editingRmType && (
              <div className="absolute bottom-4 right-4 text-xs text-slate-500 max-w-[120px] sm:max-w-[200px] break-words">
                Created : {formatDateTimeIST(editingRmType.created_at)}
              </div>
            )}
            <div className="flex gap-2 mt-8">
              <button
                type="submit"
                className="px-4 py-2 rounded bg-[#245658] text-white"
              >
                Update
              </button>
              <button
                type="button"
                onClick={closeEditRmTypeModal}
                className="px-4 py-2 rounded border border-gray-400"
              >
                Cancel
              </button>
            </div>
          </form>
        </Modal>

        <Modal
          open={showAddRecipe}
          onClose={closeRecipeModal}
          title="Add Product"
        >
          <form
            onSubmit={handleSaveRecipe}
            className="space-y-2 relative pt-5 pb-2 md:pb-0"
          >
            {recipeError && (
              <div className="bg-red-100 text-red-800 px-4 py-3 rounded-lg text-sm border border-red-300">
                {recipeError}
              </div>
            )}
<div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="mb-2 sm:mb-1">
                <label className="block text-sm text-black mb-1">
                  Product ID
                </label>
                <select
                  value={recipeForm.recipe_id}
                  onChange={(e) =>
                    setRecipeForm((prev) => ({
                      ...prev,
                      recipe_id: e.target.value,
                    }))
                  }
                  className="w-full px-3 py-2 rounded border border-gray-300"
                  required
                >
                  <option value="">Select Product ID</option>
                  {recipeIdOptions.map((id) => (
                    <option key={id} value={id}>
                      {id}
                    </option>
                  ))}
                </select>
                {!editingRecipeDbId && availableRecipeIds.length === 0 && (
                  <p className="mt-1 text-xs text-red-600">
                    All recipe IDs from 1 to 20 are already used.
                  </p>
                )}
              </div>
              <div>
              <label className="block text-sm text-black mb-1">
                Product Name
              </label>
              <input
                type="text"
                value={recipeForm.name}
                onChange={(e) =>
                  setRecipeForm((prev) => ({ ...prev, name: e.target.value }))
                }
                className="w-full px-3 py-2 rounded border border-gray-300"
                placeholder="Enter the product name"
                required
              />
              
            </div>
      </div>
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <label className="block text-sm text-black">
                  Raw Materials
                </label>
                <button
                  type="button"
                  onClick={addRecipeRow}
                  className="px-2 py-1 rounded border border-gray-600 text-sm text-black"
                >
                  + Add Material
                </button>
              </div>

              {recipeForm.materials.map((material, index) => (
                <div
                  key={`recipe-material-${index}`}
                  className="grid grid-cols-1 md:grid-cols-12 gap-2 items-end"
                >
                  <div className="md:col-span-7">
                    <label className="block text-xs text-black mb-1">
                      Raw Material
                    </label>
                    <select
                      value={material.rm_name}
                      onChange={(e) =>
                        updateRecipeRow(index, "rm_name", e.target.value)
                      }
                      className="w-full px-3 py-2 rounded border border-gray-300"
                      required
                    >
                      <option value="">Select</option>
                      {namedRmTypes.map((rm) => (
                          <option
                            key={`recipe-rm-${rm.id || rm.name}`}
                            value={rm.name}
                          >
                            {formatRmSlotLabel(rm.rno)} — {formatRmLabel(rm.name, 25)}
                          </option>
                        ))}
                    </select>
                  </div>
                  <div className="md:col-span-5">
                    <label className="block text-xs text-black mb-1">
                      Weight (kg)
                    </label>
                    <div className="flex items-center justify-center gap-2">
                      <input
                        type="number"
                        step="any"
                        min="0"
                        value={material.quantity}
                        onChange={(e) =>
                          updateRecipeRow(index, "quantity", e.target.value)
                        }
                        className="w-full px-3 py-2 rounded border border-gray-300"
                        required
                      />
                      <button
                        type="button"
                        onClick={() => removeRecipeRow(index)}
                        className="w-1/4 px-3 py-2 rounded border border-gray-600 text-black text-sm "
                      >
                        X
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>

            <div className="flex gap-2 p-2 justify-end">
          
              <button
                type="button"
                onClick={closeRecipeModal}
                className="px-4 py-2 rounded border border-gray-400"
              >
                Cancel
              </button>
                  <button
                type="submit"
                className="px-4 py-2 rounded bg-[#245658] text-white"
              >
                Save Recipe
              </button>
            </div>
          </form>
        </Modal>
        {/* password */}

        {/* Change PIN Button */}

        <PopupDialog
          open={Boolean(rmTypeToDelete)}
          title="Delete Raw Material "
          message={
            rmTypeToDelete
              ? `Delete raw material  "${rmTypeToDelete.name}"?`
              : ""
          }
          onClose={() => setRmTypeToDelete(null)}
          onConfirm={confirmDeleteRmType}
          confirmText="Delete"
          danger
        />

        <PopupDialog
          open={Boolean(recipeToDelete)}
          title="Delete Recipe"
          message={
            recipeToDelete ? `Delete recipe "${recipeToDelete.name}"?` : ""
          }
          onClose={() => {
            setRecipeToDelete(null);
            setIsEditingRecipe(false);
            setSelectedRecipe(null);
            setRecipeError("");
          }}
          onConfirm={confirmDeleteRecipe}
          confirmText="Delete"
          danger
        />

        <PopupDialog
          open={Boolean(popupMessage)}
          title="Error"
          message={popupMessage}
          onClose={() => setPopupMessage("")}
        />
        {pinDialog}
      </div>
    </div>
  );
}