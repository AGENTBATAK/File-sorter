from pathlib import Path
import os

path = Path(r"C:\Users\swast\Downloads")

dim =[r"C:\Other_things",r"C:\txtss",r"C:\Pdf",r"C:\something",r"C:\Videos",r"C:\application",r"C:\zip_file",r"C:\Other_things"]
for di in dim:
    #print(di)
    download_path = Path(di)
    for file_path in download_path.iterdir():
            if file_path.suffix.lower() in [".pdf" , ".txt",".mp3",".mp4",".jpg",".jpeg",".png",".exe",".zip"]:
                destination = path / file_path.name
                os.replace(file_path, destination)
            else:
                destination = path/file_path.name
                os.replace(file_path, destination)


print("\nSuccesfully reverted all files back to downloads folder")
