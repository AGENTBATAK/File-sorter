#  File Sorter

### A simple Python script that organizes your Downloads folder

##  Overview

This is a simple Python project that automatically organizes files in your Downloads folder based on their type, such as images, videos, documents, and more. It also includes a reset script that moves all files back into one folder so you can test the organizer multiple times without manually rearranging files.

The project works by scanning your Downloads folder, checking file extensions, and moving each file into its respective folder like Images, Videos, PDFs, etc. The reset script does the opposite by collecting files from those folders and placing them back into the Downloads folder.

---

##  Requirements

You need:

* Python 3 installed
* Basic understanding of Python (loops, conditions)

---

##  Folder Setup

Before running the script, create the required folders on your system such as:

* Downloads
* Pdf
* txtss
* something
* Videos
* application
* zip_file
* Other_things

These paths are currently set for a Windows system, so you may need to modify them based on your setup.

---

##  Using Your Own Folder Locations

If you want to run this project on your system, update the folder paths in the code:

* Open the script and find lines where `Path(...)` is used
* Replace them with your own paths

Example:

```python
download_path = Path(r"C:\Users\your_username\Downloads")
```

Replace `"your_username"` with your actual username.

You can also change destination folders:

```python
Path(r"C:\Pdf")
Path(r"C:\Videos")
```

You can rename or move these anywhere (Desktop, Documents, etc.).

---

##  Important Notes

* Make sure all folders exist before running the script, or add:

  ```python
  folder.mkdir(exist_ok=True)
  ```
* Always use raw strings (`r"..."`) for Windows paths
* For macOS/Linux:

  ```python
  Path("/Users/your_username/Downloads")
  ```
* Double-check your `download_path` to avoid moving wrong files
* If duplicate file names exist, files may be overwritten

---

##  How to Use

1. Run the organizer script → sorts files from Downloads
2. Run the reset script → moves files back for testing

This allows you to test and improve the script easily.

---

##  Learning Outcome

This project helped me understand:

* Working with files using `pathlib`
* Handling file extensions properly
* Debugging logical errors
* Building a real-world Python script

---

##  Future Improvements

* Auto-create folders
* Handle duplicate filenames
* Add logging
* Build a simple GUI

---

##  Note

Make sure that the source folder (Downloads) and destination folders are on the **same drive**, otherwise file moving may fail.



## For better understanding :- https://drive.google.com/file/d/1GfLSynp6Kp5_ourz9GCli8Wq9cBHC7ZN/view?usp=drive_link   
## A small video i made regarding what happend so far




