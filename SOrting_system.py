from pathlib import Path
import os


download_path = Path(r"C:\Users\swast\Downloads")

for file_path in download_path.iterdir():
    if file_path.suffix.lower() == ".pdf":
        path = Path(r"C:\Pdf")
        destination = path / file_path.name
        os.replace(file_path, destination)
        
    elif file_path.suffix.lower() == ".txt":
        txt_folder = Path(r"C:\txtss")
        destination = txt_folder/file_path.name
        os.replace(file_path,destination)

    elif file_path.suffix.lower() in [".png",".jpeg",".jpg"]:
        something_folder = Path(r"C:\something")
        destination = something_folder/file_path.name
        os.replace(file_path,destination)

    elif file_path.suffix.lower() in [".mp4" ,".mp3"]:
        video_folder = Path(r"C:\Videos")
        destination = video_folder/file_path.name
        os.replace(file_path, destination)

    elif file_path.suffix.lower() in [".exe"]:
        application_folder = Path(r"C:\application")
        destination = application_folder/file_path.name
        os.replace(file_path, destination)

    elif file_path.suffix.lower() == ".zip":
        zip_file_folder = Path(r"C:\zip_file")
        destination = zip_file_folder/file_path.name
        os.replace(file_path, destination)

    else:
        random_folder = Path(r"C:\Other_things")
        destination = random_folder/file_path.name
        os.replace(file_path, destination)


print("\nSuccesfully Sorted the download folder :)")